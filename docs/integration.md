# Integration

How a consumer repo adopts SlopGuard. Three files and one settings call;
about ten minutes, most of it deciding your test command.

## 1. Caller workflow

Copy `examples/caller-workflow.yml` to `.github/workflows/slopguard.yml`
in your repo. Replace the placeholder with the full commit SHA of the
SlopGuard revision you adopt. Pin by SHA, never by tag or branch: the
pin is what stops a PR from re-pointing the gate that judges it.

Set the inputs:

- `test-command`: runs your suite and writes JUnit XML. Leave empty to
  skip the test-rerun job (not recommended; it is the load-bearing
  gate).
- `junit-glob`: where the reports land, default `junit*.xml`.
- `run-demo`: leave true if the repo has a UI.
- `run-dependency-review`: needs the dependency graph enabled on the
  repo (Settings, Code security). Turn off until it is.

Each gate reports as `gates / <gate-name>`. Those exact strings are what
the ruleset requires.

## 2. Ruleset

CI that can be ignored is advice. Apply the ruleset:

```sh
scripts/apply-ruleset.sh <owner>/<repo>
```

Run it from a SlopGuard checkout with `gh` authenticated as a repo
admin. The default ruleset (`rulesets/default.json`) requires a PR to
the default branch, requires all eight gate checks in strict mode
(branch must be up to date), blocks force pushes and deletions,
enforces the conventional-commit subject shape server-side, pins the
required checks to the GitHub Actions app so a forged status cannot
satisfy them, and ships with an empty bypass list.

If you do not run the test-rerun or demo jobs, remove their contexts
from the JSON before applying; a required check that never reports
blocks every merge.

## 3. Pre-commit hooks (optional, recommended)

Add to `.pre-commit-config.yaml` in your repo:

```yaml
repos:
  - repo: https://github.com/phamTuan207/slopguard
    rev: <full commit SHA>
    hooks:
      - id: slopguard-pii-scan
      - id: slopguard-commit-msg
      - id: slopguard-dash-check
```

Then `pre-commit install --hook-type pre-commit --hook-type commit-msg`.
Hooks fail closed if `python3` is missing. They are fast feedback only:
`--no-verify` skips them, which is why every hook has a CI twin. Never
treat a green local hook as evidence.

## 4. Config

Add `.slopguard.json` at your repo root as needed:

```json
{
  "pii": {"denylist": ".slopguard-denylist.txt", "exclude": ["vendor/**"]},
  "commit": {"trailers": ["Task", "Test-Author", "Grader", "Trace"]},
  "test_integrity": {"test_globs": ["tests/**"], "source_globs": ["src/**"]},
  "scope": {"allowed": ["src/**", "tests/**", "docs/**"], "max_lines": 1000},
  "demo": {"dir": "demo/", "ui_globs": ["src/components/**", "**/*.tsx"]}
}
```

Scope can also be declared per PR under `## Scope` with `- path: <glob>`
lines, which suits repos where the blast radius differs per task.

## 5. Protect the gate itself

Add CODEOWNERS entries for the files that define your gates:

```
.github/ @you
.pre-commit-config.yaml @you
.slopguard.json @you
.slopguard-denylist.txt @you
```

With a single-account fleet, do not require approvals on normal PRs
(authors cannot approve their own PRs and everything deadlocks). Require
code-owner review only on these gate paths, so editing the examiner is
the one change class that always needs a human.

## Upgrades

Gate upgrades are pin bumps: a PR in your repo changing the SHA in the
caller workflow (and the `rev` in pre-commit config). Review it like any
dependency update. Dependabot can open these PRs for you
(`package-ecosystem: github-actions`).

## What SlopGuard does not do

- It does not judge whether a claim is honest, only whether evidence
  exists, is fresh, and is bound to the diff. Honesty still needs a
  grader who is not the author.
- It does not replace push protection; enable that too.
- It does not run your UI. Demo media proves a surface was captured;
  driving the real user path is your verification skill's job.
