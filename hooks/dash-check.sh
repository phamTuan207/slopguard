#!/usr/bin/env bash
# Pre-commit wrapper: dash check on the markdown files passed by pre-commit.
set -u
here="$(cd "$(dirname "$0")/.." && pwd)"
command -v python3 >/dev/null 2>&1 || { echo "slopguard: python3 missing, failing closed"; exit 2; }
exec python3 "$here/scripts/dash_check.py" "$@"
