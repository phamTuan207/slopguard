#!/usr/bin/env python3
"""demo_check: UI changes must carry demo media from the change itself.

Usage:
  demo_check.py --diff-file <path> [--body-file <path>]

If the diff touches UI paths (config "demo.ui_globs", default common web
globs), the diff must also add at least one media file (png/jpg/gif/mp4/
webm) under the demo dir (config "demo.dir", default "demo/"), and the PR
body must name that file. The gate decides by path; the author cannot
declare "no demo needed".
"""
import argparse
import fnmatch
import json
import os
import sys

DEFAULT_UI_GLOBS = ["**/*.tsx", "**/*.jsx", "**/*.vue", "**/*.svelte",
                    "**/*.html", "**/*.css", "**/*.scss",
                    "src/components/**", "app/**", "pages/**",
                    "public/**", "templates/**"]
MEDIA_EXT = (".png", ".jpg", ".jpeg", ".gif", ".mp4", ".webm", ".mov")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--diff-file", required=True)
    ap.add_argument("--body-file")
    args = ap.parse_args()

    cfg = {}
    if os.path.exists(".slopguard.json"):
        with open(".slopguard.json", encoding="utf-8") as fh:
            cfg = json.load(fh).get("demo", {})
    ui_globs = cfg.get("ui_globs", DEFAULT_UI_GLOBS)
    demo_dir = cfg.get("dir", "demo/")

    try:
        with open(args.diff_file, encoding="utf-8", errors="replace") as fh:
            diff = fh.read()
    except OSError as exc:
        print(f"demo_check: cannot read diff: {exc}", file=sys.stderr)
        return 2

    changed = []
    for l in diff.splitlines():
        if l.startswith("+++ b/"):
            changed.append(l[6:])
        elif l.startswith("diff --git "):
            parts = l.split(" b/", 1)
            if len(parts) == 2:
                changed.append(parts[1])
    changed = list(dict.fromkeys(changed))
    ui_changed = [f for f in changed
                  if any(fnmatch.fnmatch(f, g) for g in ui_globs)]
    if not ui_changed:
        print("demo_check: clean (no UI paths touched)")
        return 0

    demo_files = [f for f in changed
                  if f.startswith(demo_dir) and f.lower().endswith(MEDIA_EXT)]
    problems = []
    if not demo_files:
        problems.append(
            f"UI paths changed ({', '.join(ui_changed[:3])}) but no demo "
            f"media added under {demo_dir} (png/jpg/gif/mp4/webm)")
    else:
        body = ""
        if args.body_file and os.path.exists(args.body_file):
            with open(args.body_file, encoding="utf-8", errors="replace") as fh:
                body = fh.read()
        if not any(os.path.basename(f) in body for f in demo_files):
            problems.append("demo media present but not named in the PR body: "
                            + ", ".join(demo_files))

    for p in problems:
        print("DEMO:", p)
    if problems:
        print("demo_check: FAIL")
        return 1
    print("demo_check: clean")
    return 0


if __name__ == "__main__":
    sys.exit(main())
