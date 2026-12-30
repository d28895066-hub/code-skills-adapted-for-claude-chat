from .base import Platform

# Cursor's docs page for skills currently redirects to
# https://docs.grok.com/build/agents-window/skills, which lists .cursor/skills/.
PLATFORM = Platform(
    id="cursor",
    title="Cursor skills",
    folder=".cursor/skills",
    docs="https://cursor.com/docs/context/skills",
    verified="2026-12-30",
    fields=frozenset({"disable-model-invocation", "metadata"}),
    paths_field="paths",
    always_hint="a .cursor/rules file (target cursor-rules)",
    editor_mentions=True,
)
