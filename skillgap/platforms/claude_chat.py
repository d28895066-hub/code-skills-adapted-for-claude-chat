from .base import Platform

PLATFORM = Platform(
    id="claude-chat",
    title="Claude chat (claude.ai)",
    folder="",  # uploaded as a ZIP whose top level is the skill folder
    docs="https://claude.com/docs/skills/how-to",
    verified="2026-12-30",
    always_hint="project instructions or personal preferences",
    reserved_words=("claude", "anthropic"),
    has_repo=False,
    inject="(ask the user to paste the output of `{command}`)",
    inject_note="became a request for the user to paste the command's output",
)
