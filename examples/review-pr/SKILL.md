---
name: review-pr
description: Review a pull request for bugs and risky changes. Use when asked to review a PR or a diff.
disable-model-invocation: true
allowed-tools: Bash(git:*) Read
context: fork
hooks:
  PostToolUse:
    - matcher: Edit
      hooks:
        - type: command
          command: npm run lint
---

# Review a pull request

Pull request: $ARGUMENTS

Changed files:

!`git diff --stat main`

1. Read `references/checklist.md`.
2. Start two reviewers with the Task tool: one for bugs, one for security.
3. Run `python3 ${CLAUDE_SKILL_DIR}/scripts/summary.py` on their notes.
