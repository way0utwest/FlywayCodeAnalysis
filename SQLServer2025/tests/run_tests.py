"""Lint each fixture and compare SS25 violations with its '-- expect:' line.

Usage: python tests/run_tests.py   (needs the plugin installed)
"""
import pathlib
import re
import sys

from sqlfluff.core import FluffConfig, Linter

root = pathlib.Path(__file__).parent / "fixtures"
cfg = FluffConfig(overrides={"dialect": "tsql", "rules": "SS25"})
linter = Linter(config=cfg)
failed = 0
for path in sorted(root.glob("*/*.sql")):
    text = path.read_text(encoding="utf-8")
    m = re.match(r"-- expect: (.*)", text)
    expected = [] if m.group(1).strip() == "none" else [e.strip() for e in m.group(1).split(",")]
    got = []
    for v in linter.lint_string(text).get_violations():
        code = v.rule_code()
        if code.startswith("SSNEW_"):
            got.append(f"SS25_{int(code[-4:])}:{v.line_no}")
    ok = sorted(got) == sorted(expected) and (path.parent.name == "fail") == bool(expected)
    print(("PASS " if ok else "FAIL ") + str(path.relative_to(root)))
    if not ok:
        failed += 1
        print("  expected:", expected, "\n  got:     ", got)
sys.exit(1 if failed else 0)
