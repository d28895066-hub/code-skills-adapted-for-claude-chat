"""Small, dependency-free frontmatter reader.

Rule files in the wild are not always valid YAML (`globs: *.ts` is a YAML
alias error, yet it is what Cursor writes). So we read top-level keys line by
line and keep the raw text of each key, which lets us write it back untouched.
"""
import re

KEY = re.compile(r"^([A-Za-z0-9_-]+):(?:[ \t]+(.*)|)$")
TRUE = {"true", "yes", "on", "1"}


class FrontmatterError(ValueError):
    pass


def split(text):
    """Return (values, raw_blocks, body, first_body_line)."""
    text = text.lstrip("\ufeff").replace("\r\n", "\n")
    lines = text.split("\n")
    if lines[0].rstrip() != "---":
        return {}, {}, text, 1
    end = next((i for i in range(1, len(lines)) if lines[i].rstrip() == "---"), None)
    if end is None:
        raise FrontmatterError("frontmatter is opened with '---' but never closed")

    blocks, key = {}, None
    for line in lines[1:end]:
        match = KEY.match(line)
        if match:
            key = match.group(1)
            blocks[key] = [line]
        elif key:
            blocks[key].append(line)
        elif line.strip() and not line.lstrip().startswith("#"):
            raise FrontmatterError(f"cannot read frontmatter line: {line!r}")
    values = {k: _value(v) for k, v in blocks.items()}
    raw = {k: "\n".join(v).rstrip() for k, v in blocks.items()}
    return values, raw, "\n".join(lines[end + 1:]).lstrip("\n"), _body_line(lines, end)


def _body_line(lines, end):
    i = end + 1
    while i < len(lines) - 1 and not lines[i]:
        i += 1
    return i + 1


def _scalar(text):
    text = text.strip()
    if text[:1] in ('"', "'"):
        pattern = r'"((?:[^"\\]|\\.)*)"' if text[0] == '"' else r"'((?:[^']|'')*)'"
        match = re.match(pattern + r"\s*(?:#.*)?$", text, re.S)
        if not match:
            raise FrontmatterError(f"cannot read quoted value: {text[:60]}")
        if text[0] == "'":
            return match[1].replace("''", "'")
        return re.sub(r"\\(.)", lambda m: {"n": "\n", "t": "\t"}.get(m[1], m[1]), match[1])
    return re.sub(r"(^|\s)#.*$", "", text).strip()


def _value(block):
    head = (KEY.match(block[0]).group(2) or "").strip()
    rest = [line.strip() for line in block[1:] if line.strip()]
    if re.fullmatch(r"[>|][+-]?\d?(\s+#.*)?", head):  # '#' is plain text in here
        return (" " if head[0] == ">" else "\n").join(rest)
    if head[:1] in ('"', "'"):
        try:
            return _scalar(head)
        except FrontmatterError:
            return _scalar(" ".join([head] + rest))
    rest = [line for line in rest if not line.startswith("#")]
    head = _scalar(head)
    if head.startswith("["):
        text = " ".join([head] + [_scalar(line) if line[:1] not in "\"'" else line for line in rest])
        if not text.endswith("]"):
            raise FrontmatterError(f"cannot read list: {text[:60]}")
        return [_scalar(part) for part in split_commas(text[1:-1])]
    if rest and not head:
        if all(line.startswith("- ") for line in rest):
            return [_scalar(line[2:]) for line in rest]
        if not re.match(r"[\w-]+:(\s|$)", rest[0]):
            return " ".join(_scalar(line) for line in rest)
        return "\n".join(rest)  # nested map: opaque to us, kept raw
    return " ".join([head] + [_scalar(line) for line in rest]).strip()


def split_commas(text):
    """Split on commas that are not inside braces or quotes."""
    parts, depth, quote, current = [], 0, "", ""
    for char in text:
        if quote:
            quote = "" if char == quote else quote
        elif char in "\"'":
            quote = char
        elif char in "{[":
            depth += 1
        elif char in "}]":
            depth -= 1
        elif char == "," and depth <= 0:
            parts.append(current)
            current = ""
            continue
        current += char
    parts.append(current)
    return [p.strip() for p in parts if p.strip()]


def as_list(value):
    if not value:
        return []
    return [v for v in value if v] if isinstance(value, list) else split_commas(value)


def as_bool(value):
    return str(value).strip().lower() in TRUE


def quote(text):
    """Quote a string so any YAML reader gets the same value."""
    escaped = text.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n").replace("\t", "\\t")
    return f'"{escaped}"'
