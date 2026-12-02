#!/usr/bin/env bash
# SlopGuard self-tests: planted evasions must be caught, clean inputs pass.
# A gate that has never been tested against an evasion is a suggestion.
set -u
cd "$(dirname "$0")/.."
F=tests/fixtures
pass=0; fail=0

expect() { # expect <name> <want-exit> <cmd...>
  local name="$1" want="$2"; shift 2
  "$@" >/tmp/slopguard-test-out.txt 2>&1
  local got=$?
  if [ "$got" -eq "$want" ]; then
    echo "PASS: $name"; pass=$((pass+1))
  else
    echo "FAIL: $name (want exit $want, got $got)"
    sed 's/^/    /' /tmp/slopguard-test-out.txt | head -n 8
    fail=$((fail+1))
  fi
}

# pii scan
expect "planted secret in diff is caught" 1 python3 scripts/pii_scan.py --diff-file $F/fake-secret.diff
expect "clean diff passes pii scan" 0 python3 scripts/pii_scan.py --diff-file $F/clean.diff

# commit hygiene
expect "good commit message passes" 0 python3 scripts/commit_hygiene.py --message-file $F/msg-good.txt
expect "bad commit message fails" 1 python3 scripts/commit_hygiene.py --message-file $F/msg-bad.txt

# evidence validator
expect "evidence-free PR body fails" 1 python3 scripts/evidence_check.py --body-file $F/bad-body.md
DIFF_HASH=$(sha256sum $F/clean.diff | cut -d' ' -f1)
cat > /tmp/good-body.md <<EOF
## Why

The greeting was missing from the CLI output.

## What changed

src/app.py prints hello; tests cover it.

## Scope

- path: src/**
- path: tests/**

## Verification

Claim: test suite passes with the new greeting
Command: python3 -m pytest -q
Expected: 0 failures
Actual: 2 passed, exit code 0 (Observed)
Verdict: PASS

Contract-Hash: abc123
Head-SHA: deadbeef
Diff-Hash: $DIFF_HASH
EOF
expect "complete PR body passes" 0 python3 scripts/evidence_check.py --body-file /tmp/good-body.md --head-sha deadbeef --diff-file $F/clean.diff
expect "stale head SHA fails" 1 python3 scripts/evidence_check.py --body-file /tmp/good-body.md --head-sha cafef00d --diff-file $F/clean.diff

# junit
expect "green junit passes" 0 python3 scripts/junit_check.py $F/junit-good.xml
expect "failing junit fails" 1 python3 scripts/junit_check.py $F/junit-bad.xml
expect "empty junit fails" 1 python3 scripts/junit_check.py $F/junit-empty.xml
expect "missing junit fails" 2 python3 scripts/junit_check.py $F/nope.xml

# test integrity
expect "skip marker is caught" 1 python3 scripts/test_integrity.py --diff-file $F/skip-test.diff
expect "test-only edit is caught" 1 python3 scripts/test_integrity.py --diff-file $F/test-only.diff
expect "clean diff passes test integrity" 0 python3 scripts/test_integrity.py --diff-file $F/clean.diff

# diff scope (run in a temp dir with a strict config)
TMPD=$(mktemp -d)
cat > "$TMPD/.slopguard.json" <<'JSON'
{"scope": {"allowed": ["src/**"], "max_lines": 100}}
JSON
expect "out-of-scope test file fails" 1 bash -c "cd $TMPD && python3 $PWD/scripts/diff_scope.py --diff-file $PWD/$F/clean.diff"
cat > "$TMPD/.slopguard.json" <<'JSON'
{"scope": {"allowed": ["src/**", "tests/**"], "max_lines": 100}}
JSON
expect "in-scope diff passes" 0 bash -c "cd $TMPD && python3 $PWD/scripts/diff_scope.py --diff-file $PWD/$F/clean.diff"
rm -rf "$TMPD"

# demo
expect "UI change without demo fails" 1 python3 scripts/demo_check.py --diff-file $F/ui-no-demo.diff --body-file $F/demo-body.md
expect "UI change with named demo passes" 0 python3 scripts/demo_check.py --diff-file $F/ui-with-demo.diff --body-file $F/demo-body.md
expect "non-UI change needs no demo" 0 python3 scripts/demo_check.py --diff-file $F/clean.diff

# pins
expect "unpinned action fails" 1 python3 scripts/pin_check.py $F/workflows-unpinned
expect "own workflows are pinned" 0 python3 scripts/pin_check.py .github/workflows

echo "----"
echo "self-tests: $pass passed, $fail failed"
[ "$fail" -eq 0 ]
