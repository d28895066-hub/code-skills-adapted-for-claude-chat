"""Platform-neutral skill, and the findings we report about it."""
import re
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path

from . import frontmatter as fm

# Verdicts, worst first.
LOST = "lost"            # the target has no equivalent; behaviour disappears
MANUAL = "manual"        # needs a human decision; left as it was
UNKNOWN = "undocumented" # kept, but the target's docs do not say what happens
REWRITTEN = "rewritten"  # converted to the target's own mechanism
VERDICTS = (LOST, MANUAL, UNKNOWN, REWRITTEN)


@dataclass(frozen=True)
class Finding:
    verdict: str
    feature: str
    message: str
    where: str = ""


@dataclass
class Skill:
    name: str
    description: str
    body: str
    body_line: int = 1
    paths: list = field(default_factory=list)
    always: bool = False
    manual_only: bool = False
    fields: dict = field(default_factory=dict)  # remaining frontmatter, parsed
    raw: dict = field(default_factory=dict)     # remaining frontmatter, verbatim
    file: str = "SKILL.md"
    root: Path = None                           # folder with companion files, if any
    origin: str = "claude-code"                 # platform it was written for

    def companions(self):
        """Return (files that travel with the skill, files left behind).

        Symlinks are never followed.
        """
        if not self.root:
            return [], []
        found, skipped = [], []
        for path in sorted(self.root.rglob("*")):
            rel = path.relative_to(self.root)
            if any(p in {".git", "__pycache__"} for p in rel.parts):
                continue
            if "node_modules" in rel.parts:
                if path.name == "node_modules":
                    skipped.append(rel)
                continue
            linked = any((self.root / Path(*rel.parts[:i + 1])).is_symlink() for i in range(len(rel.parts)))
            if linked:
                skipped.append(rel)
            elif path.is_file() and str(rel) != self.file:
                found.append(rel)
        return found, skipped


CODEX_CONFIG = Path("agents") / "openai.yaml"
NO_IMPLICIT = re.compile(r"^\s*allow_implicit_invocation:\s*(?:false|no|off)\b", re.M | re.I)


def slug(text):
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:64].strip("-") or "skill"


def detect_origin(path):
    """Guess the platform from the file name and folder. Default: Claude Code."""
    parts = path.resolve().parts
    if path.suffix == ".mdc":
        return "cursor-rules"
    if path.name.endswith(".instructions.md") or ".github" in parts:
        return "copilot"
    for folder, origin in ((".agents", "codex"), (".codex", "codex"),
                           (".gemini", "gemini"), (".cursor", "cursor")):
        if folder in parts:
            return origin
    if (path.parent / CODEX_CONFIG).is_file():
        return "codex"
    return "claude-code"


def load(path, origin=None):
    """Read a skill folder, SKILL.md, command, .mdc or .instructions.md file."""
    path = Path(path)
    if path.is_dir():
        entry = next((path / n for n in ("SKILL.md", "skill.md") if (path / n).is_file()), None)
        if not entry:
            raise FileNotFoundError(f"no SKILL.md in {path}")
        path = entry
    values, raw, body, line = fm.split(path.read_text(encoding="utf-8"))
    is_skill = path.name.lower() == "skill.md"
    default = path.resolve().parent.name if is_skill else path.name.split(".")[0]

    def take(key, fallback=""):
        raw.pop(key, None)
        return values.pop(key, fallback)

    description = take("description")
    extra = take("when_to_use")
    paths = []
    for key in ("paths", "globs", "applyTo"):
        paths += [p for p in fm.as_list(take(key)) if p not in paths]
    always = fm.as_bool(take("alwaysApply", "false")) or paths == ["**"]
    origin = origin or detect_origin(path)
    manual_only = fm.as_bool(take("disable-model-invocation", "false"))
    if origin == "cursor-rules" and not (description or paths or always):
        manual_only = True  # Cursor only loads such a rule when it is @-mentioned
    if is_skill and (path.parent / CODEX_CONFIG).is_file():
        config = (path.parent / CODEX_CONFIG).read_text(encoding="utf-8")
        manual_only = manual_only or bool(NO_IMPLICIT.search(config))
    return Skill(
        name=str(take("name") or default),
        description=" ".join(f"{description} {extra}".split()),
        body=body,
        body_line=line,
        paths=[] if always else paths,
        always=always,
        manual_only=manual_only,
        fields=values,
        raw=raw,
        file=path.name,
        root=path.parent if is_skill else None,
        origin=origin,
    )
