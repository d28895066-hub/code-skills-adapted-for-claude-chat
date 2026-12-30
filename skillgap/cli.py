import argparse
import sys
from pathlib import Path

from . import __version__
from .engine import convert
from .frontmatter import FrontmatterError
from .model import LOST, MANUAL, VERDICTS, load
from .platforms import all_platforms

HEADINGS = {
    "lost": "LOST (no equivalent)",
    "manual": "NEEDS YOU (left as it was)",
    "undocumented": "UNDOCUMENTED (kept, may be ignored)",
    "rewritten": "REWRITTEN (works differently)",
}


def report(skill, target, findings):
    out = [f"{skill.name} -> {target.title}", f"(read as {skill.origin}; change it with --from)"]
    for verdict in VERDICTS:
        group = [f for f in findings if f.verdict == verdict]
        if group:
            out += ["", HEADINGS[verdict]]
            out += [f"  - {f.feature}: {f.message}" + (f"  [{f.where}]" if f.where else "") for f in group]
    if not findings:
        out += ["", "No known gaps."]
    out += ["", f"Source: {target.docs} (read {target.verified})"]
    return "\n".join(out)


def matrix(skill, platforms):
    rows = [("target", "lost", "needs you", "undocumented", "rewritten")]
    worst = False
    for target in platforms.values():
        findings = convert(skill, target)[1]
        counts = [sum(f.verdict == v for f in findings) for v in VERDICTS]
        worst |= bool(counts[0] or counts[1])
        rows.append((target.id, *map(str, counts)))
    widths = [max(len(r[i]) for r in rows) for i in range(5)]
    table = "\n".join("  ".join(c.ljust(w) for c, w in zip(r, widths)).rstrip() for r in rows)
    return f"{skill.name} (read as {skill.origin})\n\n{table}\n\nDetails: skillgap check PATH --to TARGET", worst


def write(skill, files, copies, out, force):
    out = Path(out)
    if skill.root and (out.resolve() == skill.root.resolve() or skill.root.resolve() in out.resolve().parents):
        raise FileExistsError("the output folder is inside the skill; choose another one with -o")
    plan = {out / rel: text.encode("utf-8") for rel, text in files.items()}
    for rel, dest in copies:
        plan[out / dest] = (skill.root / rel).read_bytes()
    for path in plan:
        for part in [path, *path.parents]:
            if part == out:
                break
            if part.is_symlink():
                raise FileExistsError(f"{part} is a symbolic link; refusing to write through it")
    existing = [str(p) for p in plan if p.exists()]
    if existing and not force:
        raise FileExistsError(f"{existing[0]} already exists (use --force to replace)")
    for path, data in plan.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    return sorted(map(str, plan))


def main(argv=None):
    platforms = all_platforms()
    parser = argparse.ArgumentParser(prog="skillgap", description="See what an agent skill loses before you port it.")
    parser.add_argument("--version", action="version", version=__version__)
    sub = parser.add_subparsers(dest="command", required=True)
    check = sub.add_parser("check", help="report the gaps, write nothing")
    check.add_argument("path")
    check.add_argument("--to", choices=platforms, help="one target; omit to compare all")
    check.add_argument("--strict", action="store_true", help="exit 1 if anything is lost or needs you")
    conv = sub.add_parser("convert", help="write the converted skill and report the gaps")
    conv.add_argument("path")
    conv.add_argument("--to", choices=platforms, required=True)
    conv.add_argument("-o", "--out", default="converted", help="output folder (default: converted)")
    conv.add_argument("--force", action="store_true", help="replace existing files")
    for command in (check, conv):
        command.add_argument("--from", dest="origin", choices=platforms,
                             help="platform it was written for (default: guessed from the path)")
    sub.add_parser("platforms", help="list targets and the docs they are based on")
    args = parser.parse_args(argv)

    if args.command == "platforms":
        for p in platforms.values():
            print(f"{p.id:12} {p.title:26} {p.verified}  {p.docs}")
        return 0
    try:
        skill = load(args.path, args.origin)
        if args.command == "check" and not args.to:
            text, bad = matrix(skill, platforms)
            print(text)
            return int(args.strict and bad)
        target = platforms[args.to]
        files, findings, copies = convert(skill, target)
        if args.command == "convert":
            for path in write(skill, files, copies, args.out, args.force):
                print("wrote", path)
            print()
        print(report(skill, target, findings))
        bad = any(f.verdict in (LOST, MANUAL) for f in findings)
        return int(args.command == "check" and args.strict and bad)
    except (OSError, UnicodeDecodeError, FrontmatterError) as error:
        print(f"skillgap: {error}", file=sys.stderr)
        return 2
