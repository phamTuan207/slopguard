# Gates

Each gate is a deterministic script in `scripts/`, run by the reusable
workflow `.github/workflows/gates.yml`. Verdicts are boolean: the job
passes or the PR does not merge (once the ruleset names the check as
required). Local hooks mirror a subset for fast feedback and are never
the enforcement layer.

Config lives in the consumer repo's `.slopguard.json`. All keys are
optional; defaults are shown per gate.

## pii-scan

- Script: `scripts/pii_scan.py`
- Enforcement: pre-commit hook on staged files; CI job on the PR diff
  (added lines only). GitHub push protection sits in front of both for
  known credential formats.
- Blocks: AWS and GitHub token shapes, private keys, JWTs, generic
  `api_key = "..."` assignments, email addresses, IPv4 addresses, home
  directory paths, person-framing phrases (text that attributes
  decisions to an individual instead of stating the engineering
  reason), plus any term in the project denylist.
- Bypass risk: local hook is bypassable by design (`--no-verify`); the
  CI job is not, short of editing the caller workflow (see gate
  self-protection in the README). Allowlist lines (example domains,
  loopback, documentation IPs) are built in; the denylist is for shapes,
  never live secret values.
- Config: `pii.denylist` (default `.slopguard-denylist.txt`),
  `pii.exclude` (default `["vendor/**", "tests/fixtures/**"]`).

## commit-hygiene

- Script: `scripts/commit_hygiene.py`
- Enforcement: commit-msg hook locally; CI job over the PR commit range;
  the ruleset's commit message pattern server-side for the subject shape.
- Blocks: subjects that are not conventional-commit shaped
  (`feat|fix|docs|style|refactor|perf|test|build|ci|chore|revert`,
  optional scope, max 72 chars), and commits missing required trailers.
- Default trailers: `Task`, `Test-Author`, `Grader`, `Trace`. These make
  every commit answer: which task, who wrote the tests, who graded, and
  which trace to replay.
- Bypass risk: hook bypassable; CI and ruleset are not. Merge commits
  are exempt.
- Config: `commit.trailers`.

## evidence

- Script: `scripts/evidence_check.py`
- Enforcement: CI job on the PR body, extracted from the event payload
  file (never interpolated into shell).
- Blocks: missing `## Why`, `## What changed`, `## Scope`, or
  `## Verification` headings; no claim block; claim blocks missing
  Claim/Command/Expected/Actual/Verdict lines; verdicts outside
  PASS/FAIL/BLOCKED; evidence labels outside the closed set (Observed,
  Source-backed, User-reported, Inferred, Unknown, Contradicted);
  missing binding tuple (`Contract-Hash:`, `Head-SHA:`, `Diff-Hash:`);
  a Head-SHA or Diff-Hash that does not match the actual PR head and
  diff; red-flag phrases ("should work", "probably works", and friends).
- Why the binding matters: evidence recorded against an older diff is
  stale the moment the branch moves. The hash check makes staleness a
  machine fact instead of a review opinion.
- Bypass risk: none short of editing the caller workflow. The validator
  checks presence and binding, not honesty of the claim text; honesty is
  what the test-rerun and demo gates are for.

## test-rerun

- Script: `scripts/junit_check.py`, run after the consumer's
  `test-command` input.
- Enforcement: CI job. The suite runs on the runner; the JUnit report is
  uploaded as an artifact named with the head SHA and parsed by the
  gate.
- Blocks: test command failure, missing report (upload fails the job),
  unparseable report, zero tests, any failures or errors. Skipped tests
  are counted and printed; pair with test-integrity to stop new skips.
- Config: workflow inputs `test-command`, `junit-glob`.

## test-integrity

- Script: `scripts/test_integrity.py`
- Enforcement: CI job on the PR diff plus PR body.
- Blocks: test files changed with no source files changed, unless the
  PR body carries a `Contract-Revision:` line explaining why the tests
  legitimately moved; added skip or only markers across pytest, Jest,
  Go, JUnit, and Rust conventions.
- Config: `test_integrity.test_globs`, `test_integrity.source_globs`
  (default: any non-test code file counts as source).

## diff-scope

- Script: `scripts/diff_scope.py`
- Enforcement: CI job on the PR diff.
- Blocks: changed paths outside the declared scope, and diffs larger
  than `scope.max_lines` (default 1000). Scope is declared either in
  `.slopguard.json` (`scope.allowed`) or in the PR body under
  `## Scope` as `- path: <glob>` lines. Undeclared scope fails: silence
  is not permission.
- Config: `scope.allowed`, `scope.max_lines`.

## demo

- Script: `scripts/demo_check.py`
- Enforcement: CI job on the PR diff plus PR body.
- Blocks: diffs touching UI paths (config `demo.ui_globs`) that add no
  media file under `demo.dir` (default `demo/`), or whose demo file is
  not named in the PR body. The gate decides by path; the author cannot
  declare a UI change demo-free.
- Note: v1 accepts media committed in the diff. CI-produced artifacts
  (Playwright traces, recordings) are the upgrade path; name the file in
  the PR body either way so a human can find it.

## supply-chain

- Steps: `actions/dependency-review-action` plus
  `scripts/pin_check.py`.
- Enforcement: CI job.
- Blocks: newly added dependencies with known vulnerabilities or
  disallowed licenses (dependency review; needs the dependency graph
  enabled, toggle with `run-dependency-review`), and any workflow action
  not pinned to a full 40-character commit SHA. Local actions (`./...`)
  are allowed; Docker actions are skipped by the pin check.
- Config: workflow input `run-dependency-review`.

## Self-tests

`tests/run-tests.sh` plants one evasion per gate (a fake secret, a skip
marker, a test-only edit, an evidence-free PR body, a stale head SHA, an
empty JUnit report, an out-of-scope path, a UI change with no demo, an
unpinned action) and asserts each gate catches it, plus clean inputs
that must pass. This repo's own CI runs the suite on every push and PR.
A gate with no planted evasion is a suggestion.
