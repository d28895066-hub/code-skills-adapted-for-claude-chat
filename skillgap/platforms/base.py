"""What we need to know about a platform. Copy an existing module to add one."""
import re
from dataclasses import dataclass

from .. import frontmatter as fm
from ..engine import frontmatter_text


@dataclass(frozen=True)
class Platform:
    id: str
    title: str
    folder: str                       # where project skills live, "" if uploaded
    docs: str                         # official page the facts below come from
    verified: str                     # date someone last read that page, YYYY-MM-DD
    fields: frozenset = frozenset()   # frontmatter documented beyond name/description
    spec_fields: bool = True          # keeps the optional Agent Skills spec fields
    paths_field: str = ""             # frontmatter key that activates by file glob
    always: bool = False              # supports always-on instructions
    always_hint: str = "AGENTS.md"
    manual_note: str = ""             # set when "manual only" is kept another way
    reserved_words: tuple = ()
    needs_description: bool = True
    max_description: int = 1024
    companions: bool = True           # a skill may carry more files
    has_repo: bool = True             # works inside the user's repository
    claude_code_syntax: bool = False  # understands $ARGUMENTS and friends
    editor_mentions: bool = False     # understands @Codebase and friends
    manual_drops_activation: bool = False
    inject: str = "(run `{command}` and use its output)"
    inject_note: str = "became an instruction to run the command; it no longer runs beforehand"

    def entry(self, name):
        return f"{self.folder}/{name}/SKILL.md".lstrip("/")

    def render(self, name, description, front, kept, body, skill):
        plain = re.match(r"[a-z]", name) and name not in {"true", "false", "yes", "no", "on", "off", "null", "y", "n"}
        items = {"name": name if plain else fm.quote(name), "description": fm.quote(description), **front}
        if skill.manual_only and "disable-model-invocation" in self.fields:
            items["disable-model-invocation"] = True
        return {self.entry(name): frontmatter_text(items, kept) + body}
