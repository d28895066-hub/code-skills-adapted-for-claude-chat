from pathlib import Path

import pytest
import yaml

from skillgap import frontmatter as fm
from skillgap.cli import main
from skillgap.engine import convert
from skillgap.model import load
from skillgap.platforms import all_platforms

P = all_platforms()
EXAMPLE = Path(__file__).parent.parent / "examples" / "review-pr"


def make(tmp_path, text, name="SKILL.md", folder="demo"):
    path = tmp_path / folder / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def verdicts(skill, target):
    return {(f.feature, f.verdict) for f in convert(skill, P[target])[1]}


def test_frontmatter_shapes():
    values, raw, body, line = fm.split(
        '---\na: "x: \\"y\\""\nb: [one, "two, 2"]\nc:\n  - p\n  - q\nd: >\n  long\n  text\n'
        "e:\n  Stop: 1\nglobs: *.{ts,tsx},src/**\nf: v # note\n---\n\nBody\n")
    assert values["a"] == 'x: "y"'
    assert values["b"] == ["one", "two, 2"]
    assert values["c"] == ["p", "q"]
    assert values["d"] == "long text"
    assert raw["e"] == "e:\n  Stop: 1"
    assert fm.as_list(values["globs"]) == ["*.{ts,tsx}", "src/**"]
    assert values["f"] == "v"
    assert (body, line) == ("Body\n", 16)


def test_unclosed_frontmatter_is_an_error():
    with pytest.raises(fm.FrontmatterError):
        fm.split("---\nname: x\n")


def test_quote_round_trip():
    text = 'say "hi": C:\\new # not a comment'
    assert fm.split(f"---\nd: {fm.quote(text)}\n---\n")[0]["d"] == text


def test_claude_code_round_trip_changes_nothing():
    skill = load(EXAMPLE)
    files, findings, _ = convert(skill, P["claude-code"])
    assert findings == []
    assert files[".claude/skills/review-pr/SKILL.md"].endswith(skill.body)


def test_chat_report():
    found = verdicts(load(EXAMPLE), "claude-chat")
    assert {("hooks", "lost"), ("manual only", "lost"), ("subagents", "manual"),
            ("arguments", "rewritten"), ("repository commands", "manual")} <= found


def test_codex_keeps_manual_only():
    files, findings, _ = convert(load(EXAMPLE), P["codex"])
    assert "allow_implicit_invocation: false" in files[".agents/skills/review-pr/agents/openai.yaml"]
    assert ("manual only", "lost") not in {(f.feature, f.verdict) for f in findings}


def test_cursor_rule_to_skill_and_back(tmp_path):
    rule = make(tmp_path, "---\ndescription: React style\nglobs: src/**/*.tsx\nalwaysApply: false\n---\nUse hooks.\n",
                "react.mdc")
    skill = load(rule)
    assert (skill.name, skill.paths) == ("react", ["src/**/*.tsx"])
    text = convert(skill, P["copilot"])[0][".github/skills/react/SKILL.md"]
    assert "Applies to files matching: src/**/*.tsx" in text
    back = convert(skill, P["cursor-rules"])[0][".cursor/rules/react.mdc"]
    assert "globs: src/**/*.tsx\nalwaysApply: false" in back


def test_always_on_is_reported(tmp_path):
    rule = make(tmp_path, "---\nalwaysApply: true\n---\nBe brief.\n", "brief.mdc")
    assert ("always on", "lost") in verdicts(load(rule), "gemini")
    assert "alwaysApply: true" in convert(load(rule), P["cursor-rules"])[0][".cursor/rules/brief.mdc"]


def test_line_numbers_match_the_file(tmp_path):
    path = make(tmp_path, "---\nname: demo\ndescription: d\n---\n\nfirst\nuse $ARGUMENTS\n")
    finding = next(f for f in convert(load(path), P["codex"])[1] if f.feature == "arguments")
    assert finding.where == "SKILL.md:7"


def test_long_description_is_not_cut(tmp_path):
    path = make(tmp_path, f"---\nname: demo\ndescription: {'x' * 1100}\n---\nBody\n")
    files, findings, _ = convert(load(path), P["codex"])
    assert "x" * 1100 in files[".agents/skills/demo/SKILL.md"]
    assert any(f.feature == "description" and f.verdict == "manual" for f in findings)


def test_name_cannot_escape_output(tmp_path):
    path = make(tmp_path, "---\nname: ../../evil\ndescription: d\n---\nBody\n")
    assert list(convert(load(path), P["codex"])[0]) == [".agents/skills/evil/SKILL.md"]


def test_symlinks_are_not_copied(tmp_path):
    secret = tmp_path / "secret.txt"
    secret.write_text("private")
    path = make(tmp_path, "---\nname: demo\ndescription: d\n---\nBody\n")
    (path.parent / "link.txt").symlink_to(secret)
    assert load(path).companions() == ([], [Path("link.txt")])


def test_cli_convert_and_overwrite(tmp_path, capsys):
    out = str(tmp_path / "out")
    assert main(["convert", str(EXAMPLE), "--to", "claude-chat", "-o", out]) == 0
    assert (tmp_path / "out/review-pr/scripts/summary.py").is_file()
    assert main(["convert", str(EXAMPLE), "--to", "claude-chat", "-o", out]) == 2
    assert "already exists" in capsys.readouterr().err
    assert main(["convert", str(EXAMPLE), "--to", "claude-chat", "-o", out, "--force"]) == 0


def test_cli_exit_codes(tmp_path):
    assert main(["check", str(EXAMPLE)]) == 0
    assert main(["check", str(EXAMPLE), "--to", "gemini", "--strict"]) == 1
    assert main(["check", str(tmp_path / "missing")]) == 2


@pytest.mark.parametrize("text", [
    "flag: true\n# keep this\nd: x", "flag: true # note", 'd: "true" # note', "d: Does X.\n# internal",
    "d:\n  # front\n  - src/**\n  - lib/**", 'd: "one\n  two"', "d: 'it''s'", "d: one\n  two",
    "d: [a, 'b, c', \"d\"]", "d: [a,\n  b]", "d:\n  long\n  text", "d: a#b", "d: >-\n  a\n  b", "d: |-\n  # a\n  b",
    'd: "a \\\\ b"', "d: http://x.y/z", "d:", "d: x - y", 'd:\n  - "a: b"\n  - c',
    'd: "Use when: it fails"',
])
def test_same_values_as_yaml(text):
    def norm(v):
        return "" if v is None else str(v).lower() if isinstance(v, bool) else v
    expected = {k: norm(v) for k, v in yaml.safe_load(text).items()}
    assert fm.split(f"---\n{text}\n---\n")[0] == expected


def test_unreadable_value_is_an_error_not_a_guess():
    with pytest.raises(fm.FrontmatterError):
        fm.split('---\nd: "open\n---\n')


def test_comment_does_not_hide_manual_only(tmp_path):
    path = make(tmp_path, "---\nname: demo\ndescription: d\ndisable-model-invocation: true\n# keep\n---\nBody\n")
    assert ("manual only", "lost") in verdicts(load(path), "gemini")


def codex_skill(tmp_path, config):
    path = make(tmp_path, "---\nname: demo\ndescription: d\n---\nBody\n")
    make(tmp_path, config, "openai.yaml", "demo/agents")
    return path


def test_codex_manual_only_is_read(tmp_path):
    skill = load(codex_skill(tmp_path, "policy:\n  allow_implicit_invocation: false\n"))
    assert "disable-model-invocation: true" in convert(skill, P["claude-code"])[0][".claude/skills/demo/SKILL.md"]


@pytest.mark.parametrize("config", [
    "interface:\n  display_name: Demo\n", "policy:\n  allow_implicit_invocation: true\ninterface:\n  display_name: Demo\n",
])
def test_codex_config_is_merged(tmp_path, config):
    skill = load(codex_skill(tmp_path, config))
    skill.manual_only = True
    merged = yaml.safe_load(convert(skill, P["codex"])[0][".agents/skills/demo/agents/openai.yaml"])
    assert merged == {"interface": {"display_name": "Demo"}, "policy": {"allow_implicit_invocation": False}}


def test_text_that_becomes_active_in_claude_code(tmp_path):
    rule = make(tmp_path, "---\ndescription: d\n---\n@Codebase\nawk '{print $1}'\n!`rm -rf build`\n", "r.mdc")
    found = verdicts(load(rule), "claude-code")
    assert {("injected commands", "manual"), ("positional arguments", "manual"), ("editor mentions", "manual")} <= found
    assert ("editor mentions", "manual") not in verdicts(load(rule), "cursor")


def test_skill_dir_never_leaves_an_empty_argument(tmp_path):
    path = make(tmp_path, "---\nname: demo\ndescription: d\n---\ncd ${CLAUDE_SKILL_DIR} && rm -rf ${CLAUDE_SKILL_DIR}/tmp\n")
    text = convert(load(path), P["codex"])[0][".agents/skills/demo/SKILL.md"]
    assert "cd SKILL_DIR && rm -rf SKILL_DIR/tmp" in text


def test_scripts_and_known_names_are_checked(tmp_path):
    path = make(tmp_path, "---\nname: demo\ndescription: d\n---\nRead @src/auth.ts, use WebFetch, mail a@b.com.\n")
    make(tmp_path, "echo ${CLAUDE_SKILL_DIR} $CLAUDE_PROJECT_DIR $1\n", "a.sh", "demo/scripts")
    found = {(f.feature, f.where) for f in convert(load(path), P["codex"])[1]}
    assert found == {("file references", "SKILL.md:5"), ("built-in tools", "SKILL.md:5"), ("path variables", "scripts/a.sh:1")}


def test_manual_cursor_rule(tmp_path):
    rule = make(tmp_path, "---\ndescription:\nglobs:\nalwaysApply: false\n---\nBody\n", "r.mdc")
    assert ("manual only", "lost") in verdicts(load(rule), "gemini")


def test_manual_rule_reports_dropped_globs(tmp_path):
    path = make(tmp_path, "---\nname: demo\ndescription: d\npaths: src/**\ndisable-model-invocation: true\n---\nBody\n")
    assert ("file activation", "lost") in verdicts(load(path), "cursor-rules")


def test_accents_in_names(tmp_path):
    path = make(tmp_path, "---\nname: revisión-código\ndescription: d\n---\nBody\n")
    assert list(convert(load(path), P["codex"])[0]) == [".agents/skills/revision-codigo/SKILL.md"]


def test_refuses_symlinked_output_and_output_inside_skill(tmp_path):
    path = make(tmp_path, "---\nname: demo\ndescription: d\n---\nBody\n")
    out = tmp_path / "out"
    (out / "demo").mkdir(parents=True)
    (out / "demo" / "SKILL.md").symlink_to(tmp_path / "outside.md")
    assert main(["convert", str(path.parent), "--to", "claude-chat", "-o", str(out), "--force"]) == 2
    assert not (tmp_path / "outside.md").exists()
    assert main(["convert", str(path.parent), "--to", "claude-chat", "-o", str(path.parent / "x")]) == 2


@pytest.mark.parametrize("origin", P)
@pytest.mark.parametrize("target", P)
def test_every_pair_can_be_read_back(tmp_path, origin, target):
    """origin -> target -> loaded again keeps the name, the text and manual mode or a warning."""
    assert main(["convert", str(EXAMPLE), "--to", origin, "-o", str(tmp_path / "a")]) == 0
    first = tmp_path / "a" / P[origin].entry("review-pr")
    skill = load(first, origin)
    assert skill.manual_only or ("manual only", "lost") in verdicts(load(EXAMPLE), origin)
    files, findings, _ = convert(skill, P[target])
    assert "Review a pull request" in files[P[target].entry("review-pr")]
