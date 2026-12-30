from dataclasses import dataclass

from .. import frontmatter as fm
from ..engine import frontmatter_text
from .base import Platform


@dataclass(frozen=True)
class CursorRules(Platform):
    def entry(self, name):
        return f"{self.folder}/{name}.mdc"

    def render(self, name, description, front, kept, body, skill):
        # A rule with neither description nor globs is only used when @-mentioned.
        hide = skill.manual_only
        items = {
            "description": "" if hide else fm.quote(description),
            "globs": "" if hide else ",".join(front.get("globs", [])),
            "alwaysApply": skill.always and not hide,
        }
        text = frontmatter_text(items, kept).replace(": \n", ":\n")
        if hide and description:
            body = f"{description}\n\n{body}"
        return {self.entry(name): text + body}


PLATFORM = CursorRules(
    id="cursor-rules",
    title="Cursor rules (.mdc)",
    folder=".cursor/rules",
    docs="https://cursor.com/docs/rules",
    verified="2026-12-30",
    spec_fields=False,
    paths_field="globs",
    always=True,
    manual_note="written as a manual rule: it only loads when you @-mention it",
    max_description=0,
    companions=False,
    editor_mentions=True,
    manual_drops_activation=True,
)
