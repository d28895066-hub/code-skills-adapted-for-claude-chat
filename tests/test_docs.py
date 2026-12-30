"""The README shows real output; keep it that way."""
from pathlib import Path

from skillgap.cli import main
from skillgap.model import load
from skillgap.platforms import all_platforms

ROOT = Path(__file__).parent.parent


def test_readme_matrix_is_current(capsys):
    main(["check", str(ROOT / "examples" / "review-pr")])
    table = capsys.readouterr().out.split("\n\nDetails")[0]
    assert table in (ROOT / "README.md").read_text(encoding="utf-8")


def test_every_platform_is_in_the_readme():
    text = (ROOT / "README.md").read_text(encoding="utf-8")
    assert all(f"| `{name}` |" in text for name in all_platforms())


def test_bundled_skill_loads():
    skill = load(ROOT / "skills" / "cc-adapter")
    assert skill.name == "cc-adapter" and len(skill.description) <= 1024
