#!/usr/bin/env bash
# Pre-commit wrapper: scan staged files. Fails closed if python3 is absent.
set -u
here="$(cd "$(dirname "$0")/.." && pwd)"
command -v python3 >/dev/null 2>&1 || { echo "slopguard: python3 missing, failing closed"; exit 2; }
exec python3 "$here/scripts/pii_scan.py" --staged
