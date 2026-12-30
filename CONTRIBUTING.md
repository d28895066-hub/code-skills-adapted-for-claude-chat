# Contributing

Se aceptan issues y pull requests en español o en inglés.

## Set up

```bash
git clone https://github.com/d28895066-hub/code-skills-adapted-for-claude-chat
cd code-skills-adapted-for-claude-chat
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e . pytest pyyaml
pytest
```

## Add a platform

One file is usually enough. Wanted: Windsurf, Cline, Roo Code, OpenCode, JetBrains Junie, Aider.

1. Find the platform's **official** page about skills or rules. Blog posts are not enough.
2. Copy the closest file in `skillgap/platforms/`. `gemini.py` is the shortest; `cursor_rules.py` shows a different file format.
3. Fill in only what the page says. `fields` lists the frontmatter keys it documents. `docs` is the page, `verified` is the day you read it.
4. Run `pytest`. New platforms are found and tested automatically.
5. In `README.md`, add a row to the targets table and paste the new output of `skillgap check examples/review-pr`. A test tells you if they are out of date.

If the docs do not say whether something works, leave it out so it is reported as a gap. A wrong "it works" is worse than a cautious warning.

## Fix a fact

Platforms change. If a report is wrong, open an issue with a link to the official page, or send the one-line change and update `verified`.

## Add a check

Text checks live in `skillgap/engine.py`. Include a test with a small skill that triggers it. Use the right verdict:

- `lost`: no equivalent, the behaviour disappears
- `manual`: a person must decide
- `undocumented`: kept, but the docs do not say what happens
- `rewritten`: converted, but works differently

Do not add runtime dependencies.
