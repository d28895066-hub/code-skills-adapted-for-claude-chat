from .base import Platform

# allowed-tools is documented by GitHub:
# https://docs.github.com/en/copilot/how-tos/copilot-on-github/customize-copilot/customize-cloud-agent/add-skills
PLATFORM = Platform(
    id="copilot",
    title="GitHub Copilot / VS Code",
    folder=".github/skills",
    docs="https://code.visualstudio.com/docs/agents/reference/agent-skills-reference",
    verified="2026-12-30",
    fields=frozenset({
        "argument-hint", "user-invocable", "disable-model-invocation", "context", "allowed-tools",
    }),
    always_hint=".github/copilot-instructions.md",
)
