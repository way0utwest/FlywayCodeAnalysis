"""Check the FlywayRules wrapper the way Flyway loads it: from a folder, not pip.

Usage: python tools/build_flyway_rules.py && python tools/test_flyway_rules.py

Needs sqlfluff but NOT the three packs installed (uninstall them, or use a clean venv,
or the packs would be loaded twice). Loads FlywayRules under an arbitrary module name,
registers it as a SQLFluff plugin, then lints every fixture from all three packs with all
rule sets enabled and compares each pack's own codes with its '-- expect:' line.
"""
import importlib.util
import pathlib
import re
import sys

from sqlfluff.core import FluffConfig, Linter
from sqlfluff.core.plugin.host import get_plugin_manager

root = pathlib.Path(__file__).resolve().parent.parent
plugin_dir = root / "FlywayRules"

spec = importlib.util.spec_from_file_location(
    "customer_rules", plugin_dir / "__init__.py", submodule_search_locations=[str(plugin_dir)]
)
module = importlib.util.module_from_spec(spec)
sys.modules["customer_rules"] = module
spec.loader.exec_module(module)
get_plugin_manager().register(module, name="customer_rules")

linter = Linter(config=FluffConfig(overrides={"dialect": "tsql", "rules": "SS2019*,SS2022*,SS2025*"}))
failed = 0
for prefix, pack in (("SS2019_", "SQLServer2019"), ("SS2022_", "SQLServer2022"), ("SS2025_", "SQLServer2025")):
    for path in sorted((root / pack / "tests" / "fixtures").glob("*/*.sql")):
        text = path.read_text(encoding="utf-8")
        m = re.match(r"-- expect: (.*)", text)
        expected = [] if m.group(1).strip() == "none" else [e.strip() for e in m.group(1).split(",")]
        got = [f"{v.rule_code()}:{v.line_no}" for v in linter.lint_string(text).get_violations()
               if v.rule_code().startswith(prefix)]
        ok = sorted(got) == sorted(expected)
        print(("PASS " if ok else "FAIL ") + f"{pack}/{path.parent.name}/{path.name}")
        if not ok:
            failed += 1
            print("  expected:", expected, "\n  got:     ", got)
sys.exit(1 if failed else 0)
