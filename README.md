# SlopGuard

Hard gates for AI coding agents. SlopGuard blocks three things that prompt
rules keep failing to block: secrets and personal information entering a
repo, unprofessional commits, and pull requests that look green without
real evidence behind them. Every gate is a script with a boolean verdict.
Ship or bounce. There is no partial pass.

## Why this exists

These gates come from running a real multi-agent fleet and reading its
own error logs. In that fleet's records, roughly 11% of logged errors
were false "done" claims: work reported complete that was not. In a
53-task benchmark run, 5.7% of tasks needed a rerun after being marked
finished. In a 60-case edge sweep, 13.3% of cases did not pass on the
first attempt. Those numbers are the motivation, not SlopGuard's
performance. The pattern behind them is consistent: an agent asked
nicely in a prompt will still, under load, edit the test instead of the
code, report success from a stale screenshot, or paste a credential into
a config file. A prompt is a suggestion. A required status check is not.

So SlopGuard moves the rules out of prompts and into machines:

- CI reruns the tests itself. An agent's claim that tests pass is never
  an input.
- The diff is scanned for secrets and personal information before merge,
  and the local hook catches most of it before push.
- Test files cannot change without source changes, and skip markers
  cannot be added quietly.
- Changed paths must match the scope declared in the PR body.
- The PR body must carry an evidence block bound to the exact head SHA
  and diff hash, so a rebase invalidates stale evidence automatically.
- UI changes must include demo media named in the PR body.
- Every third-party action is pinned to a full commit SHA.

## Quickstart

1. Add the caller workflow to your repo: copy
   `examples/caller-workflow.yml` to `.github/workflows/slopguard.yml`
   and replace the placeholder SHA with a SlopGuard commit SHA. Set
   `test-command` to the command that runs your suite and writes JUnit
   XML.
2. Apply the ruleset so the checks actually block merges:
   `scripts/apply-ruleset.sh <owner>/<repo>` (needs `gh` with admin
   access). This requires a PR, the gate checks in strict mode, blocks
   force pushes and deletions, and enforces the commit subject shape
   server-side.
3. Optional but recommended: add the pre-commit hooks for fast local
   feedback (see `docs/integration.md`). Hooks are convenience, never
   enforcement; every hook has a CI twin.

Then open a PR. Watch the gates bounce the first sloppy one. That is the
product working.

## The gates

| Gate | Blocks | Failure it prevents |
|---|---|---|
| pii-scan | Secrets, tokens, private keys, emails, IPs, home paths, person-framing text in the diff | A credential or personal detail entering history, where deleting it later is not enough |
| commit-hygiene | Non-conventional subjects, missing Task/Test-Author/Grader/Trace trailers | Unparseable history at agent volume; commits nobody can trace to a task or a grader |
| evidence | PR bodies without headings, claim blocks, labels, or the binding tuple; stale head SHA or diff hash | "Done" claims with no fresh, checkable evidence behind them |
| test-rerun | Missing, empty, or red JUnit reports from CI's own run | Green badges from suites that never ran, or ran empty |
| test-integrity | Test-only edits, added skip/only markers | The classic cheat: edit the test until it passes |
| diff-scope | Changed paths outside the declared scope, oversized diffs | Collateral edits to shared code nobody agreed to touch |
| demo | UI changes with no demo media, or demo media not named in the PR body | "Look, it opens" screenshots offered as proof of a user flow |
| supply-chain | New risky dependencies, unpinned actions | Typosquatted packages and moved action tags |

## The five layers

1. **Server secrets.** GitHub push protection stops known credential
   formats before they reach history. Free for public repos; turn on
   delegated bypass so only the repo owner can approve an exception.
2. **Local hooks.** pre-commit runs the same checks on staged files.
   Fast, and trivially bypassed with `--no-verify`, which is exactly why
   nothing here relies on hooks alone.
3. **CI required checks.** The reusable workflow in this repo, pinned by
   SHA, called from a thin file in your repo. This is the real gate.
4. **Ruleset.** Requires the PR, the checks in strict mode, and the
   commit shape. Empty bypass list: changing the gate is a deliberate
   settings act by the repo owner, not a flag on a command.
5. **Gate self-protection.** Keep `.github/` and gate config under
   CODEOWNERS in your repo, and treat caller-workflow edits as gate
   changes. The pinned SHA means a PR cannot edit the checks judging it.

## Bypass policy

Only the repo owner can bypass, through the ruleset settings, and the
reason belongs in the PR that needed it. Agents never bypass. If a gate
is wrong, fix the gate in a PR like any other change; the self-tests in
`tests/` exist so a weakened gate fails loudly.

## Configuration

Consumers can add `.slopguard.json` to their repo root. Knobs include
PII denylist path and exclusions, required commit trailers, test and
source globs, scope paths and max lines, and demo UI globs and
directory. See `docs/gates.md` for the full list.

## Docs

- `docs/gates.md`: each gate, its enforcement point, bypass risk, config.
- `docs/integration.md`: adopting SlopGuard in a consumer repo, step by
  step, including how gate upgrades flow.

## License

MIT. See `LICENSE`.
