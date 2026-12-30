"""Contract every platform must meet. New platforms are covered automatically."""
import re
from datetime import date
from pathlib import Path

import pytest

from skillgap import frontmatter as fm
from skillgap.engine import convert
from skillgap.model import load
from skillgap.platforms import all_platforms

EXAMPLE = Path(__file__).parent.parent / "examples" / "review-pr"
PLATFORMS = list(all_platforms().values())


@pytest.fixture(params=PLATFORMS, ids=lambda p: p.id)
def target(request):
    return request.param


def test_facts_have_a_source(target):
    assert target.docs.startswith("https://")
    date.fromisoformat(target.verified)


def test_output_is_readable_and_stays_inside(target):
    files, _, copies = convert(load(EXAMPLE), target)
    assert target.entry("review-pr") in files
    for path in [*files, *(dest for _, dest in copies)]:
        assert not path.startswith("/") and ".." not in path
    values, _, body, _ = fm.split(files[target.entry("review-pr")])
    assert values and "Review a pull request" in body


def test_nothing_disappears_silently(target):
    """Each frontmatter field is either written or reported."""
    skill = load(EXAMPLE)
    files, findings, _ = convert(skill, target)
    text = files[target.entry("review-pr")]
    reported = {f.feature for f in findings}
    for key in skill.raw:
        assert re.search(rf"^{key}:", text, re.M) or key in reported, key
    assert "disable-model-invocation: true" in text or "manual only" in reported


def test_no_claude_code_syntax_left(target):
    if target.claude_code_syntax:
        return
    text = convert(load(EXAMPLE), target)[0][target.entry("review-pr")]
    assert "$ARGUMENTS" not in text and "!`" not in text and "${CLAUDE_" not in text
