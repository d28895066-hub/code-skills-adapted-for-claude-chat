"""Tabla Markdown con las skills cargadas en una sesión de Claude Code o Cursor.

Uso: python skill_usage.py [sesion.jsonl]
"""
import json
import os
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

CLAUDE = Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude") / "projects"
CURSOR = Path.home() / ".cursor" / "projects"
BAR = 12


def find_session():
    if os.environ.get("CLAUDECODE"):
        # Con ID no se busca otra sesión: daría una tabla equivocada sin avisar.
        files = CLAUDE.glob(f"*/{os.environ.get('CLAUDE_CODE_SESSION_ID') or '*'}.jsonl")
    else:
        files = CURSOR.glob("*/agent-transcripts/*/*.jsonl")
    return max(files, key=lambda f: f.stat().st_mtime, default=None)


def read_rows(path):
    with open(path, encoding="utf-8", errors="replace") as lines:
        for line in lines:
            try:
                row = json.loads(line)
            except ValueError:
                continue  # la última línea puede estar a medio escribir
            if isinstance(row, dict):
                yield row


def content_of(row):
    message = row.get("message")
    content = message.get("content") if isinstance(message, dict) else None
    if isinstance(content, str):
        return [{"type": "text", "text": content}]
    return [b for b in content or [] if isinstance(b, dict)]


def count(path):
    """Devuelve ({skill: Counter(quién)}, intentos fallidos, es_cursor)."""
    path = Path(path)
    is_cursor = "agent-transcripts" in path.parts
    calls, failed, typed, restored = {}, set(), {}, set()
    command = None
    reads = Counter()
    sources = [(path, "agente")]
    sources += [(f, "subagente") for f in sorted((path.with_suffix("") / "subagents").rglob("*.jsonl"))]

    for file, who in sources:
        for row in read_rows(file):
            attachment = row.get("attachment")
            if isinstance(attachment, dict) and attachment.get("type") == "invoked_skills":
                restored.update(s.get("name") for s in attachment.get("skills") or [])
            for block in content_of(row):
                kind, data = block.get("type"), block.get("input")
                if kind == "tool_use" and isinstance(data, dict):
                    if is_cursor:
                        found = re.search(r"([^\\/]+)[\\/]SKILL\.md$", str(data.get("path", "")))
                        if block.get("name") == "Read" and found:
                            reads[found[1]] += 1
                    elif block.get("name") == "Skill" and data.get("skill"):
                        calls[block.get("id")] = (data["skill"].lstrip("/"), who)
                elif kind == "tool_result" and block.get("is_error"):
                    failed.add(block.get("tool_use_id"))
                elif kind == "text" and row.get("type") == "user" and who == "agente":
                    text = block.get("text", "")
                    if row.get("isMeta"):
                        # Con sourceToolUseID la cargó el agente, no el comando del usuario.
                        if text.startswith("Base directory for this skill:") and not row.get("sourceToolUseID"):
                            if command:
                                typed[command[0]] = command[1]
                            command = None
                    elif text.startswith(("<command-message>", "<command-name>")):
                        name = re.search(r"<command-name>/?([^<]+)</command-name>", text)
                        # /model y similares también son comandos; solo las skills cargan su carpeta.
                        command = (row.get("uuid"), name[1]) if name else None

    usage = defaultdict(Counter)
    for skill, times in reads.items():
        usage[skill]["agente"] += times
    for call_id, (skill, who) in calls.items():
        if call_id not in failed:
            usage[skill][who] += 1
    for skill in typed.values():
        usage[skill]["usuario"] += 1
    rejected = [calls[call_id] for call_id in calls if call_id in failed]
    for skill, who in list(rejected):
        # Una llamada interrumpida puede quedar cargada: Claude Code la recupera al resumir la sesión.
        if skill in restored and skill not in usage:
            usage[skill][who] += 1
            rejected.remove((skill, who))
    return dict(usage), len(rejected), is_cursor


def render(path, usage, failed, is_cursor):
    ranked = sorted(usage.items(), key=lambda item: (-sum(item[1].values()), item[0]))
    total = sum(sum(who.values()) for _, who in ranked)
    out = ["### 📊 Skills cargadas en la sesión", "",
           f"**{'Cursor' if is_cursor else 'Claude Code'}** · sesión `{Path(path).stem[:8]}` · "
           f"skills distintas: **{len(ranked)}** · cargas: **{total}**", ""]
    if ranked:
        top = sum(ranked[0][1].values())
        out += ["| # | Skill | Cargas | Veces | Quién la cargó |", "|--:|:--|:--|--:|:--|"]
        for place, (skill, who) in enumerate(ranked, 1):
            filled = max(1, round(sum(who.values()) / top * BAR))
            bar = "█" * filled + "░" * (BAR - filled)
            people = " · ".join(f"{name} {times}" for name, times in who.most_common())
            out.append(f"| {place} | `{skill.replace('|', '')}` | {bar} | **{sum(who.values())}** | {people} |")
    else:
        out.append("No se ha cargado ninguna skill en esta sesión.")
    out += ["", "_Cuenta cuántas veces se cargó cada skill, no cuántas veces se aplicó._"]
    if failed:
        out += ["", f"_Intentos rechazados o fallidos, sin contar: {failed}._"]
    if is_cursor:
        out += ["", "_Conteo aproximado: Cursor solo registra la lectura de cada SKILL.md._"]
    return "\n".join(out)


def main():
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8")  # la consola de Windows no siempre usa UTF-8
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else find_session()
    if not path or not path.is_file():
        sys.exit("No encontré la sesión. Pasa la ruta de su archivo .jsonl.")
    print(render(path, *count(path)))


if __name__ == "__main__":
    main()
