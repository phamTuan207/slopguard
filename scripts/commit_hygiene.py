#!/usr/bin/env python3
"""commit_hygiene: conventional-commit subjects + required trailers.

Usage:
  commit_hygiene.py --range <base>..<head>   lint every non-merge commit
  commit_hygiene.py --message-file <path>    lint one message (commit-msg hook)

Required trailers (configurable in .slopguard.json "commit.trailers"):
  Task, Test-Author, Grader, Trace
"""
import json
import os
import re
import subprocess
import sys

SUBJECT = re.compile(
    r"^(feat|fix|docs|style|refactor|perf|test|build|ci|chore|revert)"
    r"(\([a-z0-9._/-]+\))?!?: .{1,72}$")


def required_trailers():
    if os.path.exists(".slopguard.json"):
        with open(".slopguard.json", encoding="utf-8") as fh:
            cfg = json.load(fh).get("commit", {})
        if "trailers" in cfg:
            return cfg["trailers"]
    return ["Task", "Test-Author", "Grader", "Trace"]


def check_message(text, trailers, label):
    problems = []
    lines = text.strip().splitlines()
    if not lines:
        return [f"{label}: empty commit message"]
    subject = lines[0].strip()
    if subject.startswith(("Merge ", "Revert \"")):
        return []
    if not SUBJECT.match(subject):
        problems.append(
            f"{label}: subject is not conventional-commit shaped: {subject!r}")
    found = set()
    for line in lines[1:]:
        m = re.match(r"^([A-Za-z][A-Za-z-]*):\s*\S", line.strip())
        if m:
            found.add(m.group(1))
    for t in trailers:
        if t not in found:
            problems.append(f"{label}: missing required trailer '{t}:'")
    return problems


def main():
    trailers = required_trailers()
    problems = []
    args = sys.argv[1:]
    if args[:1] == ["--message-file"]:
        with open(args[1], encoding="utf-8", errors="replace") as fh:
            problems = check_message(fh.read(), trailers, "commit-msg")
    elif args[:1] == ["--range"]:
        out = subprocess.run(
            ["git", "log", "--no-merges", "--format=%H%x00%B%x1e", args[1]],
            capture_output=True, text=True)
        if out.returncode != 0:
            print(f"commit_hygiene: git log failed for {args[1]}", file=sys.stderr)
            return 2
        for record in out.stdout.split("\x1e"):
            record = record.strip()
            if not record:
                continue
            sha, _, body = record.partition("\x00")
            problems += check_message(body, trailers, sha[:8])
    else:
        print(__doc__, file=sys.stderr)
        return 2
    for p in problems:
        print("COMMIT HYGIENE:", p)
    if problems:
        print("commit_hygiene: FAIL")
        return 1
    print("commit_hygiene: clean")
    return 0


if __name__ == "__main__":
    sys.exit(main())
