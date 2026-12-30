# skillgap

**See what an agent skill loses before you port it.**

[Español](README.es.md) · [Add a platform](CONTRIBUTING.md)

Claude, Copilot, Codex and Gemini CLI can all read a `SKILL.md`. That does not mean they do the same thing with it. A hook that blocked a dangerous command, a skill that only ran when you typed its name, a `$ARGUMENTS` placeholder: copy the file and these can stop working without an error.

`skillgap` lists what is lost, what needs a decision from you, and what it could rewrite. It also writes the converted skill.

```console
$ skillgap check examples/review-pr
review-pr (read as claude-code)

target        lost  needs you  undocumented  rewritten
claude-chat   3     2          1             3
claude-code   0     0          0             0
codex         2     1          1             4
copilot       1     1          0             3
cursor        2     1          1             3
cursor-rules  4     2          0             3
gemini        3     1          1             3
```

```console
$ skillgap check examples/review-pr --to codex
review-pr -> OpenAI Codex
(read as claude-code; change it with --from)

LOST (no equivalent)
  - context: runs in the main conversation instead of a separate subagent
  - hooks: hooks will not run; anything they enforced is no longer enforced

NEEDS YOU (left as it was)
  - subagents: names another product's agents; use the target's own or sequential passes  [SKILL.md:24]
...
```

## Install

Python 3.11 or later, no dependencies. It is not on PyPI yet.

```bash
pip install git+https://github.com/d28895066-hub/code-skills-adapted-for-claude-chat
```

## Use

```bash
skillgap check my-skill/                       # compare every target
skillgap check my-skill/ --to gemini           # details for one
skillgap check my-skill/ --to codex --strict   # exit 1 on gaps, for CI
skillgap convert my-skill/ --to copilot -o out # write the converted files
skillgap platforms                             # targets and their sources
```

It reads a skill folder, a `SKILL.md`, a Claude Code command (`.md`), a Cursor rule (`.mdc`) or a Copilot `.instructions.md` file.

| Target | Writes |
|---|---|
| `claude-code` | `.claude/skills/<name>/` |
| `claude-chat` | `<name>/`, ready to zip and upload |
| `copilot` | `.github/skills/<name>/` |
| `codex` | `.agents/skills/<name>/` |
| `gemini` | `.gemini/skills/<name>/` |
| `cursor` | `.cursor/skills/<name>/` |
| `cursor-rules` | `.cursor/rules/<name>.mdc` |

The original platform is guessed from the path. If the guess is wrong, set it with `--from`.

## What it will not do

- **It reads text, not intent.** Checks are pattern-based. They can miss a dependency written in plain words, and they can flag a skill that only mentions a feature.
- **It has not run your skill.** The report comes from each platform's documentation, not from testing the skill inside each product. Test the result.
- **"Undocumented" means just that.** The official page does not say what happens.
- **Platforms change.** `skillgap platforms` shows when each page was last read.
- **It never runs code** from the skill, and it does not follow symbolic links. It tells you which files it skipped.

If you want a package manager that installs and translates skills for many more agents, look at [SkillKit](https://github.com/rohitg00/skillkit). `skillgap` does one thing: tell you what breaks.

## Also in this repository

[`skills/`](skills/) holds the skills this project grew out of: skills adapted for Claude chat, mostly in Spanish. [`skills/cc-adapter`](skills/cc-adapter/SKILL.md) covers the part a program cannot do, rewriting a skill's instructions with judgement. [`skills/skill-usage`](skills/skill-usage/SKILL.md) shows a table of how many times each skill was loaded in a session (exact in Claude Code, approximate elsewhere).

## License

The tool, its docs, the example, `skills/cc-adapter/` and `skills/skill-usage/` are [MIT](LICENSE). The archives in `skills/` keep their own terms: see [NOTICE.md](NOTICE.md).

Not affiliated with Anthropic, GitHub, OpenAI, Google or Cursor.
