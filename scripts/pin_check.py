#!/usr/bin/env python3
"""pin_check: every third-party action must be pinned to a full commit SHA.

Usage: pin_check.py [workflow-dir]   (default .github/workflows)
Local actions (./...) are allowed. Tag or branch refs fail: a moved tag
is a supply-chain attack, and agents should not be able to re-point one.
"""
import glob
import os
import re
import sys

USES = re.compile(r"^\s*(?:-\s*)?uses:\s*(\S+)\s*$")
SHA = re.compile(r"^[0-9a-f]{40}$")


def main():
    wf_dir = sys.argv[1] if len(sys.argv) > 1 else ".github/workflows"
    problems = []
    files = sorted(glob.glob(os.path.join(wf_dir, "*.yml")) +
                   glob.glob(os.path.join(wf_dir, "*.yaml")))
    for path in files:
        with open(path, encoding="utf-8", errors="replace") as fh:
            for lineno, line in enumerate(fh, 1):
                m = USES.match(line)
                if not m:
                    continue
                ref = m.group(1).strip("'\"")
                if ref.startswith("./") or ref.startswith("docker://"):
                    continue
                if "@" not in ref:
                    problems.append(f"{path}:{lineno}: unpinned action: {ref}")
                    continue
                pin = ref.rsplit("@", 1)[1]
                if not SHA.match(pin):
                    problems.append(
                        f"{path}:{lineno}: action not pinned to a full SHA: {ref}")
    for p in problems:
        print("PIN:", p)
    if problems:
        print("pin_check: FAIL")
        return 1
    print(f"pin_check: clean ({len(files)} workflow files)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
