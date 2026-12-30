from .base import Platform

PLATFORM = Platform(
    id="claude-code",
    title="Claude Code",
    folder=".claude/skills",
    docs="https://code.claude.com/docs/en/skills",
    verified="2026-12-30",
    fields=frozenset({
        "argument-hint", "arguments", "disable-model-invocation", "user-invocable",
        "allowed-tools", "disallowed-tools", "model", "effort", "context", "agent",
        "background", "hooks", "shell", "metadata", "license", "compatibility",
    }),
    paths_field="paths",
    always_hint="CLAUDE.md",
    max_description=1536,
    claude_code_syntax=True,
)
