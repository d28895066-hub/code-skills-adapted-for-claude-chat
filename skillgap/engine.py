"""Compare a skill with a target platform and build the converted files."""
import re
from pathlib import PurePosixPath

from . import frontmatter as fm
from .model import LOST, MANUAL, REWRITTEN, UNKNOWN, Finding, slug

SPEC_FIELDS = {"license", "compatibility", "metadata", "allowed-tools"}
INPUT = "USER_INPUT"
FOLDER = "SKILL_DIR"

FIELD_NOTES = {
    "hooks": "hooks will not run; anything they enforced is no longer enforced",
    "context": "runs in the main conversation instead of a separate subagent",
    "agent": "the subagent type is ignored",
    "background": "background execution is ignored",
    "model": "the target's current model is used",
    "effort": "the target's current effort level is used",
    "disallowed-tools": "tools you had blocked are NOT blocked any more",
    "allowed-tools": "tools are no longer pre-approved",
    "arguments": "named arguments are not substituted",
    "argument-hint": "no autocomplete hint",
    "user-invocable": "the skill may show up in the user's menu",
    "shell": "only affects injected commands",
}

ARGUMENTS = re.compile(r"(?<!\\)\$ARGUMENTS(?!\[|\w)")
POSITIONAL = re.compile(r"(?<!\\)\$(?:ARGUMENTS\[\d+\]|\d\b(?![.,]\d))")
INJECT = re.compile(r"(?:(?<=\s)|^)!`([^`\n]+)`", re.M)
INJECT_BLOCK = re.compile(r"^```!", re.M)
SKILL_DIR = re.compile(r"\$\{CLAUDE_SKILL_DIR\}")
OTHER_VAR = re.compile(r"\$\{CLAUDE_(?!SKILL_DIR\})\w+\}|\$CLAUDE_\w+")
SUBAGENT = re.compile(r"\bsubagent_type\b|\brun_in_background\b|\b(?:Task|Agent) tool\b"
                      r"|\b(?:Explore|Plan|general-purpose) (?:sub)?agents?\b")
TOOLS = re.compile(r"\b(?:WebFetch|WebSearch|TodoWrite|AskUserQuestion|NotebookEdit|codebase_search)\b|\bSkill tool\b")
MCP = re.compile(r"\bmcp__\w+")
MENTION = re.compile(r"(?<![\w/@])@(?:Codebase|Files|Folders|Docs|Web)\b")
INCLUDE = re.compile(r"(?<![\w/@.])@(?:\.{0,2}/|~/)?[\w-]+(?:/[\w.-]+)*\.[A-Za-z]\w{0,4}\b")
REPO = re.compile(r"\bgit (?:add|blame|branch|checkout|clone|commit|diff|fetch|log|merge|pull|push|rebase|reset|restore"
                  r"|show|stash|status|switch|tag|worktree)\b|\bgh (?:api|issue|pr|release|repo|run|workflow)\b"
                  r"|\b(?:npm|pnpm|yarn) (?:ci|install|run|test|build)\b|\bpytest\b")


def _lines(pattern, text, first, file):
    numbers = sorted({text.count("\n", 0, m.start()) + first for m in pattern.finditer(text)})
    shown = ", ".join(map(str, numbers[:8])) + (", ..." if len(numbers) > 8 else "")
    return f"{file}:{shown}" if numbers else ""


def convert(skill, target):
    """Return ({relative path: text}, [Finding], [companion files to copy])."""
    findings = []

    def add(verdict, feature, message, where=""):
        findings.append(Finding(verdict, feature, message, where))

    name = slug(skill.name)
    if name != skill.name:
        add(REWRITTEN, "name", f"'{skill.name}' is not a valid name; written as '{name}'")
    if any(word in name for word in target.reserved_words):
        add(MANUAL, "name", f"{target.title} rejects names containing: {', '.join(target.reserved_words)}")

    description = skill.description
    front = {}
    _activation(skill, target, add, front)
    if skill.paths and not target.paths_field:
        description = f"{description} Applies to files matching: {', '.join(skill.paths)}.".strip()
    if target.needs_description and not description:
        description = f"TODO: say what {name} does and when to use it."
        add(MANUAL, "description", "missing; a TODO was written because the target requires one")
    if target.max_description and len(description) > target.max_description:
        add(MANUAL, "description",
            f"{len(description)} characters, the limit is {target.max_description}; shorten it yourself")

    kept = {}
    for key, raw in skill.raw.items():
        if key in target.fields:
            kept[key] = raw
        elif key in SPEC_FIELDS and target.spec_fields:
            kept[key] = raw
            if key == "allowed-tools":
                add(UNKNOWN, key, "part of the Agent Skills spec, but the target's docs do not confirm it")
        elif key in SPEC_FIELDS - {"allowed-tools"}:
            add(LOST, key, "frontmatter field is dropped")
        else:
            add(LOST, key, FIELD_NOTES.get(key, "frontmatter field is dropped"))

    body = _body(skill, target, add)
    companions, skipped = skill.companions()
    if skipped:
        names = ", ".join(rel.as_posix() for rel in skipped[:5]) + (", ..." if len(skipped) > 5 else "")
        add(MANUAL, "companion files", f"not copied (symbolic links and node_modules are skipped): {names}")
    if companions and not target.companions:
        add(LOST, "companion files", f"{len(companions)} file(s) are not copied; a rule is a single file")
        companions = []
    for rel in companions:
        _scan_companion(skill, target, rel, add)

    files = target.render(name, description, front, kept, body, skill)
    entry = PurePosixPath(target.entry(name))
    copies = [(rel, str(entry.parent / rel.as_posix())) for rel in companions
              if str(entry.parent / rel.as_posix()) not in files]
    return files, findings, copies


def _activation(skill, target, add, front):
    if skill.paths:
        if target.paths_field:
            front[target.paths_field] = skill.paths
        else:
            add(REWRITTEN, "file activation", "globs moved into the description; loading depends on the model's judgement")
    if skill.always and not target.always:
        add(LOST, "always on", f"skills load on demand; to keep it always on use {target.always_hint}")
    if skill.manual_only and (skill.paths or skill.always) and target.manual_drops_activation:
        add(LOST, "file activation", "a manual rule cannot also load by file or always")
    if skill.manual_only and target.manual_note:
        add(REWRITTEN, "manual only", target.manual_note)
    elif skill.manual_only and "disable-model-invocation" not in target.fields:
        add(LOST, "manual only", "the model may now start this skill on its own; "
            "be careful if it deploys, sends or deletes")


def _body(skill, target, add):
    body, first, file = skill.body, skill.body_line, skill.file

    def where(pattern):
        return _lines(pattern, body, first, file)

    for pattern, feature, message in _checks(skill, target):
        if where(pattern):
            add(MANUAL, feature, message, where(pattern))
    if target.claude_code_syntax:
        return body

    if where(ARGUMENTS):
        add(REWRITTEN, "arguments", f"replaced by {INPUT} and explained at the top", where(ARGUMENTS))
    if where(INJECT):
        add(REWRITTEN, "injected commands", target.inject_note, where(INJECT))
    if where(SKILL_DIR):
        if target.companions:
            add(REWRITTEN, "path variables", f"replaced by {FOLDER} and explained at the top", where(SKILL_DIR))
        else:
            add(MANUAL, "path variables", f"replaced by {FOLDER}, but a rule has no folder of its own", where(SKILL_DIR))

    notes = []
    if ARGUMENTS.search(body):
        notes.append(f"{INPUT} below means the text the user typed with the request. Ask for it if it is missing.")
    if SKILL_DIR.search(body):
        notes.append(f"{FOLDER} below means the folder that contains this file. Put its real path in any command.")
    body = INJECT.sub(lambda m: target.inject.format(command=m[1]), body)
    body = SKILL_DIR.sub(FOLDER, body)
    body = ARGUMENTS.sub(INPUT, body)
    return "\n\n".join(notes + [body])


def _checks(skill, target):
    """Patterns in the text that need a person, as (pattern, feature, message)."""
    native = target.claude_code_syntax
    checks = []
    if not native:
        checks += [
            (POSITIONAL, "positional arguments", "not substituted; describe each input in words"),
            (INJECT_BLOCK, "injected commands", "multi-line command block is not run before the skill loads"),
            (OTHER_VAR, "path variables", "this variable is not replaced"),
            (SUBAGENT, "subagents", "names another product's agents; use the target's own or sequential passes"),
            (TOOLS, "built-in tools", "tool names differ between products; say what to do instead"),
            (INCLUDE, "file references", "@file may not be included automatically; tell the model to read the file"),
        ]
    elif skill.origin != target.id:
        checks += [
            (ARGUMENTS, "arguments", "plain text before, but Claude Code replaces it"),
            (POSITIONAL, "positional arguments", "plain text before, but Claude Code replaces it; escape it as \\$1"),
            (INJECT, "injected commands", "plain text before, but Claude Code RUNS this command when the skill loads"),
            (INJECT_BLOCK, "injected commands", "plain text before, but Claude Code RUNS this block when the skill loads"),
        ]
    if skill.origin != target.id:
        checks.append((MCP, "MCP tools", "internal tool names differ between products; name the service instead"))
    if not target.editor_mentions:
        checks.append((MENTION, "editor mentions", "Cursor @ mentions do nothing here; name the files"))
    if not target.has_repo:
        checks.append((REPO, "repository commands",
                       "chat cannot see the user's repository; have the user upload or paste what is needed"))
    return checks


def _scan_companion(skill, target, rel, add):
    data = (skill.root / rel).read_bytes()
    if b"\0" in data:
        return  # binary
    try:
        text = data.decode("utf-8").replace("\r\n", "\n")
    except UnicodeDecodeError:
        add(MANUAL, "companion files", "not UTF-8, so it was copied without being checked", rel.as_posix())
        return
    checks = _checks(skill, target)
    if not target.claude_code_syntax:
        checks += [(ARGUMENTS, "arguments", "companion files are copied as they are; edit by hand"),
                   (SKILL_DIR, "path variables", "companion files are copied as they are; edit by hand")]
    # In scripts, $1 and !`x` are ordinary code, and Claude Code only expands SKILL.md.
    skip = {POSITIONAL, INJECT, INJECT_BLOCK} | ({ARGUMENTS} if target.claude_code_syntax else set())
    for pattern, feature, message in checks:
        where = _lines(pattern, text, 1, rel.as_posix())
        if where and pattern not in skip:
            add(MANUAL, feature, message, where)


def frontmatter_text(items, kept):
    lines = ["---"]
    for key, value in items.items():
        if isinstance(value, bool):
            lines.append(f"{key}: {str(value).lower()}")
        elif isinstance(value, list):
            lines += [f"{key}:"] + [f"  - {fm.quote(v)}" for v in value]
        else:
            lines.append(f"{key}: {value}")
    return "\n".join(lines + list(kept.values()) + ["---"]) + "\n\n"
