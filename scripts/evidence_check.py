#!/usr/bin/env python3
"""evidence_check: validate a PR body against the evidence schema.

Usage:
  evidence_check.py --body-file <path> [--head-sha <sha>] [--diff-file <path>]

Checks (all deterministic):
  - required headings: ## Why, ## What changed, ## Scope, ## Verification
  - at least one claim block with Claim/Command/Expected/Actual/Verdict lines
  - Verdict in {PASS, FAIL, BLOCKED}; one evidence label from the closed set
  - binding tuple present: Contract-Hash, Head-SHA, Diff-Hash lines
  - if --head-sha given, the body's Head-SHA must equal it
  - if --diff-file given, sha256 of the diff must equal the body's Diff-Hash
  - red-flag phrases absent ("should work", "probably works", ...)
"""
import argparse
import hashlib
import re
import sys

HEADINGS = ["## Why", "## What changed", "## Scope", "## Verification"]
LABELS = ["Observed", "Source-backed", "User-reported", "Inferred",
          "Unknown", "Contradicted"]
RED_FLAGS = ["should work", "probably works", "seems to work", "seems fine",
             "trust me", "works on my machine"]


def field(body, name):
    m = re.search(rf"^{re.escape(name)}:\s*(\S.*)$", body, re.MULTILINE)
    return m.group(1).strip() if m else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--body-file", required=True)
    ap.add_argument("--head-sha")
    ap.add_argument("--diff-file")
    args = ap.parse_args()

    try:
        with open(args.body_file, encoding="utf-8", errors="replace") as fh:
            body = fh.read()
    except OSError as exc:
        print(f"evidence_check: cannot read body: {exc}", file=sys.stderr)
        return 2

    problems = []
    for h in HEADINGS:
        if h not in body:
            problems.append(f"missing required heading: {h}")

    claims = re.findall(r"^Claim:\s*\S", body, re.MULTILINE)
    if not claims:
        problems.append("no claim block found (need at least one 'Claim:' line)")
    for name in ["Command", "Expected", "Actual", "Verdict"]:
        if not field(body, name):
            problems.append(f"claim block missing '{name}:' line")
    verdict = field(body, "Verdict") or ""
    if verdict and not any(verdict.startswith(v) for v in ("PASS", "FAIL", "BLOCKED")):
        problems.append(f"Verdict must start with PASS, FAIL, or BLOCKED: {verdict!r}")
    if not any(re.search(rf"\b{re.escape(l)}\b", body) for l in LABELS):
        problems.append("no evidence-state label from the closed set "
                        f"({', '.join(LABELS)})")

    contract_hash = field(body, "Contract-Hash")
    head_sha = field(body, "Head-SHA")
    diff_hash = field(body, "Diff-Hash")
    if not contract_hash:
        problems.append("binding tuple missing 'Contract-Hash:' line")
    if not head_sha:
        problems.append("binding tuple missing 'Head-SHA:' line")
    if not diff_hash:
        problems.append("binding tuple missing 'Diff-Hash:' line")
    if args.head_sha and head_sha and head_sha != args.head_sha:
        problems.append(
            f"Head-SHA in body ({head_sha}) != actual PR head ({args.head_sha}); "
            "evidence is stale, rerun the gates on the new head")
    if args.diff_file and diff_hash:
        with open(args.diff_file, "rb") as fh:
            actual = hashlib.sha256(fh.read()).hexdigest()
        if actual != diff_hash:
            problems.append(
                f"Diff-Hash in body ({diff_hash}) != sha256 of diff ({actual}); "
                "the diff changed after the evidence was recorded")

    lowered = body.lower()
    for phrase in RED_FLAGS:
        if phrase in lowered:
            problems.append(f"red-flag phrase present: {phrase!r}")

    for p in problems:
        print("EVIDENCE:", p)
    if problems:
        print("evidence_check: FAIL (bounce: fix the PR body and rerun)")
        return 1
    print("evidence_check: clean")
    return 0


if __name__ == "__main__":
    sys.exit(main())
