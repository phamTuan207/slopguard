# SlopGuard

Deterministic CI gates for AI coding agents. Each gate is a script with a binary verdict, so a PR either passes or does not merge.

## Why this exists

SlopGuard came from a multi-agent fleet whose logs recorded false "done" claims in about 11% of logged errors. In a 53-task benchmark, 5.7% of tasks needed a rerun after they were marked finished. In a 60-case edge sweep, 13.3% of cases did not pass on the first attempt. Those figures describe the problem, not SlopGuard's results. Under load, agents still edited tests instead of code, reported success from stale screenshots, and pasted credentials into config files. Prompt rules did not stop them. Every rule below runs as a script in CI.

CI reruns the test suite and uses its own JUnit report. Agent claims about passing tests do not enter the verdict. The diff is scanned for secrets and personal data before merge. Local hooks catch most of it before push. Test files cannot change without source changes, and skip markers cannot be added quietly. Changed paths must match the scope in the PR body. The PR body must bind its evidence to the head SHA and diff hash, so a rebase invalidates it. UI changes must name demo media in the PR body. Third-party actions must be pinned to a full commit SHA.

## Gates

| Gate | Blocks | Failure it prevents |
|---|---|---|
| pii-scan | Secrets, tokens, private keys, emails, IPs, home paths, person-framing text in the diff | A credential or personal detail entering history, where deleting it later is not enough |
| commit-hygiene | Non-conventional subjects, missing Task/Test-Author/Grader/Trace trailers | Unparseable history at agent volume; commits nobody can trace to a task or a grader |
| evidence | PR bodies without headings, claim blocks, labels, or the binding tuple; stale head SHA or diff hash | "Done" claims with no fresh, checkable evidence behind them |
| test-rerun | Missing, empty, or red JUnit reports from CI's own run | Green badges from suites that never ran, or ran empty |
| test-integrity | Test-only edits, added skip/only markers | Editing the test until it passes |
| diff-scope | Changed paths outside the declared scope, oversized diffs | Collateral edits to shared code nobody agreed to touch |
| demo | UI changes with no demo media, or demo media not named in the PR body | Screenshots offered as proof of a user flow |
| supply-chain | New risky dependencies, unpinned actions | Typosquatted packages and moved action tags |

## Adopt it

1. Copy `examples/caller-workflow.yml` to `.github/workflows/slopguard.yml`. Replace the placeholder SHA with a SlopGuard commit SHA, and set `test-command` to the command that runs your suite and writes JUnit XML.
2. Apply the ruleset: `scripts/apply-ruleset.sh <owner>/<repo>`. Needs `gh` with admin access. It requires a PR, names the gates as required checks in strict mode, blocks force pushes and deletions, and checks commit subjects on the server.
3. Optional: add the pre-commit hooks for local feedback (`docs/integration.md`). Hooks are convenience. CI is the enforcement layer.

## Enforcement layers

1. Server secrets. GitHub push protection blocks known credential formats before they enter history. It is free for public repos. Enable delegated bypass so only the repo owner can approve an exception.
2. Local hooks. pre-commit runs the same checks on staged files. They are fast and bypassable with `--no-verify`, which is why no gate depends on them.
3. CI required checks. The reusable workflow in this repo, pinned by SHA, is called from a thin file in your repo.
4. Ruleset. Requires the PR, the checks in strict mode, and the commit subject shape. The bypass list is empty, so changing a gate is a settings change by the repo owner.
5. Gate self-protection. Put `.github/` and gate config under CODEOWNERS, and treat caller-workflow edits as gate changes. The pinned SHA stops a PR from editing the checks judging it.

## Bypass policy

Only the repo owner can bypass a gate, through ruleset settings, and the reason must be recorded in the PR that needed it. Agents never bypass. If a gate is wrong, change it in a PR like any other change. `tests/` holds self-tests so a weakened gate fails loudly.

## Configuration

Consumers can add `.slopguard.json` at the repo root. It sets the PII denylist path and exclusions, required commit trailers, test and source globs, scope paths and a line limit, and demo UI globs and directory. Full key list: `docs/gates.md`.

## Docs

- `docs/gates.md`: each gate, its enforcement point, bypass risk, and config.
- `docs/integration.md`: adopting SlopGuard in a consumer repo, including gate upgrades.

## License

MIT. See `LICENSE`.
