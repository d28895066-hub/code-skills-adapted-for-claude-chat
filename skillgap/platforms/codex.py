import re
from dataclasses import dataclass

from ..frontmatter import FrontmatterError
from ..model import CODEX_CONFIG, NO_IMPLICIT
from .base import Platform


@dataclass(frozen=True)
class Codex(Platform):
    def render(self, name, description, front, kept, body, skill):
        files = super().render(name, description, front, kept, body, skill)
        if skill.manual_only:
            source = skill.root / CODEX_CONFIG if skill.root else None
            existing = source.read_text(encoding="utf-8") if source and source.is_file() else ""
            files[f"{self.folder}/{name}/{CODEX_CONFIG.as_posix()}"] = _forbid_implicit(existing)
        return files


def _forbid_implicit(text):
    """Set policy.allow_implicit_invocation to false, keeping everything else."""
    if NO_IMPLICIT.search(text):
        return text
    text = re.sub(r"^[ \t]+allow_implicit_invocation:.*\n?", "", text, flags=re.M)
    line = "  allow_implicit_invocation: false\n"
    if re.search(r"^policy:[ \t]*(#.*)?$", text, re.M):
        return re.sub(r"^(policy:.*)(?:\n|$)", lambda m: m[1] + "\n" + line, text, count=1, flags=re.M)
    if re.search(r"^policy:", text, re.M):
        raise FrontmatterError("agents/openai.yaml: write 'policy:' as a block so it can be edited safely")
    return (text.rstrip() + "\n\n" if text.strip() else "") + "policy:\n" + line


PLATFORM = Codex(
    id="codex",
    title="OpenAI Codex",
    folder=".agents/skills",
    docs="https://learn.chatgpt.com/docs/build-skills",
    verified="2026-12-30",
    manual_note="kept through agents/openai.yaml (allow_implicit_invocation: false)",
)
