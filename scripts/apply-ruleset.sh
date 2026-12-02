#!/usr/bin/env bash
# Apply the SlopGuard default ruleset to a repository via the GitHub API.
# Usage: scripts/apply-ruleset.sh <owner>/<repo>
# Requires: gh authenticated with admin access to the target repo.
# Templates copy files but not settings; this script is the settings half.
set -eu
repo="${1:?usage: apply-ruleset.sh <owner>/<repo>}"
here="$(cd "$(dirname "$0")/.." && pwd)"
gh api "repos/$repo/rulesets" --method POST --input "$here/rulesets/default.json"
echo "ruleset applied to $repo"
