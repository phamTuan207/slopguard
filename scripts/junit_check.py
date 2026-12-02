#!/usr/bin/env python3
"""junit_check: parse JUnit XML reports; require tests>0, failures=0, errors=0.

Usage: junit_check.py <report.xml> [more.xml ...]
A missing or unparseable report is a failure, never a pass.
"""
import sys
import xml.etree.ElementTree as ET


def totals(path):
    tree = ET.parse(path)
    root = tree.getroot()
    suites = [root] if root.tag == "testsuite" else list(root.iter("testsuite"))
    t = f = e = s = 0
    for suite in suites:
        t += int(suite.get("tests", 0))
        f += int(suite.get("failures", 0))
        e += int(suite.get("errors", 0))
        s += int(suite.get("skipped", 0))
    return t, f, e, s


def main():
    if len(sys.argv) < 2:
        print("junit_check: no report files given", file=sys.stderr)
        return 2
    problems = []
    grand = [0, 0, 0, 0]
    for path in sys.argv[1:]:
        try:
            t, f, e, s = totals(path)
        except (OSError, ET.ParseError) as exc:
            print(f"junit_check: cannot read report {path}: {exc}",
                  file=sys.stderr)
            return 2
        grand = [g + v for g, v in zip(grand, (t, f, e, s))]
        print(f"junit {path}: tests={t} failures={f} errors={e} skipped={s}")
    t, f, e, s = grand
    if t == 0:
        problems.append("zero tests ran; an empty suite is not evidence")
    if f:
        problems.append(f"{f} test failure(s)")
    if e:
        problems.append(f"{e} test error(s)")
    for p in problems:
        print("JUNIT:", p)
    if problems:
        print("junit_check: FAIL")
        return 1
    print(f"junit_check: clean ({t} tests, {s} skipped)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
