#!/usr/bin/env python3
"""diff_scope: changed paths must stay inside the declared scope.

Usage:
  diff_scope.py --diff-file <path> [--body-file <path>]

Allowed paths come from (in order):
  1. .slopguard.json "scope.allowed" (list of globs)
  2. PR body lines under "## Scope" of the form "- path: <glob>"
If neither declares scope, the gate fails: undeclared scope is not scope.

Also enforces "scope.max_lines" (default 1000 changed lines).
"""
import argparse
import fnmatch
import json
import os
import re
import sys


def body_scope(body):
    globs = []
    in_scope = False
    for line in body.splitlines():
        if line.startswith("## "):
            in_scope = line.strip().lower().startswith("## scope")
            continue
        if in_scope:
            m = re.match(r"\s*-\s*path:\s*(\S+)\s*$", line)
            if m:
                globs.append(m.group(1))
    return globs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--diff-file", required=True)
    ap.add_argument("--body-file")
    args = ap.parse_args()

    cfg = {}
    if os.path.exists(".slopguard.json"):
        with open(".slopguard.json", encoding="utf-8") as fh:
            cfg = json.load(fh).get("scope", {})
    allowed = cfg.get("allowed")
    max_lines = int(cfg.get("max_lines", 1000))

    if not allowed and args.body_file and os.path.exists(args.body_file):
        with open(args.body_file, encoding="utf-8", errors="replace") as fh:
            allowed = body_scope(fh.read())
    if not allowed:
        print("DIFF-SCOPE: no scope declared (set scope.allowed in "
              ".slopguard.json or list '- path: <glob>' under ## Scope)")
        print("diff_scope: FAIL")
        return 1

    try:
        with open(args.diff_file, encoding="utf-8", errors="replace") as fh:
            diff = fh.read()
    except OSError as exc:
        print(f"diff_scope: cannot read diff: {exc}", file=sys.stderr)
        return 2

    changed = []
    lines_changed = 0
    for raw in diff.splitlines():
        if raw.startswith("+++ b/"):
            changed.append(raw[6:])
        elif raw.startswith("diff --git "):
            parts = raw.split(" b/", 1)
            if len(parts) == 2:
                changed.append(parts[1])
        elif (raw.startswith("+") and not raw.startswith("+++")) or \
                (raw.startswith("-") and not raw.startswith("---")):
            lines_changed += 1
    changed = list(dict.fromkeys(changed))

    problems = []
    for f in changed:
        if not any(fnmatch.fnmatch(f, g) for g in allowed):
            problems.append(f"out of scope: {f}")
    if lines_changed > max_lines:
        problems.append(f"diff too large: {lines_changed} changed lines "
                        f"> max_lines {max_lines}")

    for p in problems:
        print("DIFF-SCOPE:", p)
    if problems:
        print("diff_scope: FAIL")
        return 1
    print(f"diff_scope: clean ({len(changed)} files, {lines_changed} lines)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
