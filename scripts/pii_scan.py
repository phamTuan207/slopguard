#!/usr/bin/env python3
"""pii_scan: fail on secrets or personal information in a diff or staged files.

Usage:
  pii_scan.py --diff-file <path>     scan added lines of a unified diff
  pii_scan.py --staged               scan staged files (pre-commit)
  pii_scan.py <file> [file ...]      scan whole files
  pii_scan.py                        scan all tracked text files

Config: .slopguard.json in repo root may set:
  {"pii": {"denylist": ".slopguard-denylist.txt", "exclude": ["vendor/**"]}}

Fail-closed: any error reading input exits 2, never 0.
"""
import fnmatch
import json
import os
import re
import subprocess
import sys

PATTERNS = [
    ("aws-access-key", re.compile(r"\b(AKIA|ASIA)[0-9A-Z]{16}\b")),
    ("github-token", re.compile(r"\b(ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{20,}\b")),
    ("github-fine-grained", re.compile(r"\bgithub_pat_[A-Za-z0-9_]{20,}\b")),
    ("openai-key", re.compile(r"\bsk-(proj-)?[A-Za-z0-9_-]{20,}\b")),
    ("private-key", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    ("jwt", re.compile(r"\beyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\b")),
    ("generic-secret-assign", re.compile(
        r"(?i)\b(api[_-]?key|secret|passwd|password|access[_-]?token|auth[_-]?token)\b"
        r"\s*[:=]\s*['\"][^'\"]{8,}['\"]")),
    ("email", re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")),
    ("ipv4", re.compile(r"\b([0-9]{1,3}\.){3}[0-9]{1,3}\b")),
    ("home-path", re.compile(r"(/home/[a-z][a-z0-9_-]+|/Users/[a-z][a-z0-9_-]+)")),
    ("person-framing", re.compile(
        r"(?i)\b(the owner|owner|the user) (wants|needs|asked|ordered|said)\b"
        r"|\bper (the )?owner\b")),
]

ALLOW_LINE = re.compile(
    r"0\.0\.0\.0|127\.0\.0\.1|169\.254\.169\.254|example\.(com|org|net)"
    r"|\.example\b|noreply@github\.com|\.local\b|EXAMPLE"
    r"|(team|support|hello|contact|info|sales|noreply)@"
    r"|://[^ ]*/[0-9]+\.[0-9]+\.[0-9]+\.[0-9]+/")


def load_config():
    cfg = {}
    if os.path.exists(".slopguard.json"):
        with open(".slopguard.json", encoding="utf-8") as fh:
            cfg = json.load(fh).get("pii", {})
    return cfg


def excluded(path, globs):
    return any(fnmatch.fnmatch(path, g) for g in globs)


def scan_lines(path, lines, denylist, hits):
    for lineno, line in lines:
        if ALLOW_LINE.search(line):
            continue
        for name, pat in PATTERNS:
            if pat.search(line):
                print(f"PII HIT {path}:{lineno} [{name}]: {line.strip()[:160]}")
                hits.append(1)
        for term in denylist:
            if term and term in line:
                print(f"PII DENYLIST HIT {path}:{lineno} [term]: {line.strip()[:160]}")
                hits.append(1)


def scan_file(path, denylist, hits):
    try:
        with open(path, "rb") as fh:
            raw = fh.read()
    except OSError as exc:
        print(f"pii_scan: cannot read {path}: {exc}", file=sys.stderr)
        sys.exit(2)
    if b"\x00" in raw[:8192]:
        return
    lines = list(enumerate(raw.decode("utf-8", "replace").splitlines(), 1))
    scan_lines(path, lines, denylist, hits)


def scan_diff(diff_path, denylist, hits, globs):
    try:
        with open(diff_path, encoding="utf-8", errors="replace") as fh:
            diff = fh.read()
    except OSError as exc:
        print(f"pii_scan: cannot read diff {diff_path}: {exc}", file=sys.stderr)
        sys.exit(2)
    current = "?"
    lineno = 0
    for raw in diff.splitlines():
        if raw.startswith("+++ b/"):
            current = raw[6:]
            lineno = 0
            continue
        if raw.startswith("@@"):
            m = re.search(r"\+(\d+)", raw)
            lineno = int(m.group(1)) - 1 if m else 0
            continue
        if raw.startswith("+") and not raw.startswith("+++"):
            lineno += 1
            if not excluded(current, globs):
                scan_lines(current, [(lineno, raw[1:])], denylist, hits)
        elif not raw.startswith("-"):
            lineno += 1


def git_files(args):
    out = subprocess.run(["git"] + args, capture_output=True, text=True)
    if out.returncode != 0:
        print(f"pii_scan: git {' '.join(args)} failed", file=sys.stderr)
        sys.exit(2)
    return [l for l in out.stdout.splitlines() if l]


def main():
    cfg = load_config()
    globs = cfg.get("exclude", ["vendor/**", "tests/fixtures/**"])
    denylist = []
    deny_path = cfg.get("denylist", ".slopguard-denylist.txt")
    if os.path.exists(deny_path):
        with open(deny_path, encoding="utf-8") as fh:
            denylist = [l.strip() for l in fh
                        if l.strip() and not l.strip().startswith("#")]
    hits = []
    args = sys.argv[1:]
    if args[:1] == ["--diff-file"]:
        scan_diff(args[1], denylist, hits, globs)
    elif args[:1] == ["--staged"]:
        for f in git_files(["diff", "--cached", "--name-only", "--diff-filter=ACM"]):
            if not excluded(f, globs):
                scan_file(f, denylist, hits)
    elif args:
        for f in args:
            if not excluded(f, globs):
                scan_file(f, denylist, hits)
    else:
        for f in git_files(["ls-files"]):
            if not excluded(f, globs):
                scan_file(f, denylist, hits)
    if hits:
        print("pii_scan: FAIL (secrets or personal information found)")
        return 1
    print("pii_scan: clean")
    return 0


if __name__ == "__main__":
    sys.exit(main())
