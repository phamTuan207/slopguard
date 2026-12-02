#!/usr/bin/env bash
# Pre-commit commit-msg wrapper: $1 is the message file.
set -u
here="$(cd "$(dirname "$0")/.." && pwd)"
command -v python3 >/dev/null 2>&1 || { echo "slopguard: python3 missing, failing closed"; exit 2; }
exec python3 "$here/scripts/commit_hygiene.py" --message-file "$1"
