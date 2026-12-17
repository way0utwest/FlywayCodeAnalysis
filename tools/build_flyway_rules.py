"""Copy the SS19, SS22 and SS25 rule packs into FlywayRules/ for Flyway's custom rules path.

Usage: python tools/build_flyway_rules.py

Flyway takes one plugin folder (check.sqlfluffCustomRulesPath), so FlywayRules/__init__.py
wraps all three packs. The packs use relative imports, so the copies work under any name.
"""
import pathlib
import shutil

root = pathlib.Path(__file__).resolve().parent.parent
out = root / "FlywayRules"
packs = {
    "ss19": root / "SQLServer2019" / "sqlfluff_sqlserver2019",
    "ss22": root / "SQLServer2022" / "sqlfluff_sqlserver2022",
    "ss25": root / "SQLServer2025" / "sqlfluff_sqlserver2025",
}
for name, src in packs.items():
    dest = out / name
    if dest.exists():
        shutil.rmtree(dest)
    shutil.copytree(src, dest, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    print(f"copied {src.relative_to(root)} -> {dest.relative_to(root)}")
