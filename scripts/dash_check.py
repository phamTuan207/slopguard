#!/usr/bin/env python3
"""dash_check: fail on em dash (U+2014) or en dash (U+2013) in docs.

Usage: dash_check.py [file ...]   (default: staged markdown files)
Byte-level check so it behaves the same on every platform.
"""
import subprocess
import sys

BAD = (b"\xe2\x80\x94", b"\xe2\x80\x93")  # em dash, en dash in UTF-8


def staged_markdown():
    out = subprocess.run(
        ["git", "diff", "--cached", "--name-only", "--diff-filter=ACM"],
        capture_output=True, text=True)
    return [l for l in out.stdout.splitlines() if l.endswith(".md")]


def main():
    files = sys.argv[1:] or staged_markdown()
    hits = 0
    for path in files:
        try:
            with open(path, "rb") as fh:
                for lineno, line in enumerate(fh, 1):
                    if any(b in line for b in BAD):
                        print(f"DASH HIT {path}:{lineno}")
                        hits = 1
        except OSError:
            continue
    if hits:
        print("dash_check: FAIL (use comma, period, or hyphen)")
        return 1
    print("dash_check: clean")
    return 0


if __name__ == "__main__":
    sys.exit(main())
