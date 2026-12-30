import sys

notes = [line.strip() for line in sys.stdin if line.strip()]
print(f"{len(notes)} finding(s)")
