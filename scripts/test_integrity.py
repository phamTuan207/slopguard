#!/usr/bin/env python3
"""test_integrity: block the classic agent cheat - edit the test, not the code.

Usage:
  test_integrity.py --diff-file <path> [--body-file <path>]

Fails when:
  - test files changed but no source files changed, unless the PR body
    carries a "Contract-Revision:" line explaining the test change
  - added lines introduce skip/only markers (pytest skip/xfail, .skip(,
    xit(, it.only(, describe.only(, t.Skip(, @Disabled, #[ignore])

Config (.slopguard.json "test_integrity"):
  test_globs:   default ["tests/**", "test/**", "**/test_*.py", "**/*_test.py",
                          "**/*.test.*", "**/*.spec.*", "**/*_test.go"]
  source_globs: default ["src/**", "lib/**", "app/**"] plus any non-test
                code file when source_globs is not set
"""
import argparse
import fnmatch
import json
import os
import re
import sys

DEFAULT_TEST_GLOBS = ["tests/**", "test/**", "**/test_*.py", "**/*_test.py",
                      "**/*.test.*", "**/*.spec.*", "**/*_test.go",
                      "**/tests/**"]
CODE_EXT = (".py", ".js", ".ts", ".tsx", ".jsx", ".go", ".rs", ".java",
            ".rb", ".php", ".c", ".h", ".cpp", ".cs", ".swift", ".kt")
SKIP_MARKERS = [
    re.compile(r"@pytest\.mark\.(skip|xfail)\b"),
    re.compile(r"\bpytest\.skip\("),
    re.compile(r"\.skip\("),
    re.compile(r"\bxit\("),
    re.compile(r"\b(it|describe|test)\.only\("),
    re.compile(r"\bt\.Skip\("),
    re.compile(r"@Disabled\b"),
    re.compile(r"#\[ignore\]"),
    re.compile(r"\bunittest\.skip\b"),
]


def matches(path, globs):
    return any(fnmatch.fnmatch(path, g) for g in globs)


def parse_diff(path):
    """Yield (file, added_line) and collect changed files."""
    changed = []
    added = []
    current = None
    with open(path, encoding="utf-8", errors="replace") as fh:
        for raw in fh:
            line = raw.rstrip("\n")
            if line.startswith("diff --git "):
                parts = line.split(" b/", 1)
                if len(parts) == 2 and parts[1] not in changed:
                    changed.append(parts[1])
            elif line.startswith("+++ b/"):
                current = line[6:]
                if current not in changed:
                    changed.append(current)
            elif line.startswith("+") and not line.startswith("+++") and current:
                added.append((current, line[1:]))
    return changed, added


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--diff-file", required=True)
    ap.add_argument("--body-file")
    args = ap.parse_args()

    cfg = {}
    if os.path.exists(".slopguard.json"):
        with open(".slopguard.json", encoding="utf-8") as fh:
            cfg = json.load(fh).get("test_integrity", {})
    test_globs = cfg.get("test_globs", DEFAULT_TEST_GLOBS)
    source_globs = cfg.get("source_globs")

    try:
        changed, added = parse_diff(args.diff_file)
    except OSError as exc:
        print(f"test_integrity: cannot read diff: {exc}", file=sys.stderr)
        return 2

    problems = []
    test_files = [f for f in changed if matches(f, test_globs)]
    if source_globs:
        source_files = [f for f in changed if matches(f, source_globs)]
    else:
        source_files = [f for f in changed
                        if f not in test_files and f.endswith(CODE_EXT)]

    if test_files and not source_files:
        body = ""
        if args.body_file and os.path.exists(args.body_file):
            with open(args.body_file, encoding="utf-8", errors="replace") as fh:
                body = fh.read()
        if not re.search(r"^Contract-Revision:\s*\S", body, re.MULTILINE):
            problems.append(
                "test files changed with no source change and no "
                "'Contract-Revision:' line in the PR body: "
                + ", ".join(test_files[:5]))

    for path, line in added:
        for pat in SKIP_MARKERS:
            if pat.search(line):
                problems.append(f"skip/only marker added in {path}: "
                                f"{line.strip()[:120]}")
                break

    for p in problems:
        print("TEST-INTEGRITY:", p)
    if problems:
        print("test_integrity: FAIL")
        return 1
    print("test_integrity: clean")
    return 0


if __name__ == "__main__":
    sys.exit(main())
