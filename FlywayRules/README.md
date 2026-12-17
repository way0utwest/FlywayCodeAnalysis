# FlywayRules: SQL Server version rules for Flyway code analysis

One plugin folder for Flyway's `check.sqlfluffCustomRulesPath`. It returns the SQL Server 2019 rules (`SS2019_nnn`), the 2022 rules (`SS2022_nnn`) and the 2025 rules (`SS2025_nnn`). Flyway takes a single plugin package, so this wrapper holds the three packs in `ss19/`, `ss22/` and `ss25/`. Those folders are generated (git-ignored).

## Build

```powershell
python tools/build_flyway_rules.py
```

Run this after any change to `SQLServer2022/` or `SQLServer2025/`.

## Flyway config

`flyway.toml`:

```toml
[flyway.check]
sqlfluffCustomRulesPath = "E:/Documents/git/FlywayCodeAnalysis/FlywayRules"
rulesConfig = "sqlfluff.cfg"
```

Copy Flyway's `conf/sqlfluff.cfg` to your project and add the rule groups to `rules` (lower case, see below):

```ini
[sqlfluff]
rules = ambiguous,convention,structure,RG01,ss19,ss22,ss25
warnings = SS2025_801
```

- Target SQL Server 2017: `ss19,ss22,ss25`. Target 2019: `ss22,ss25`. Target 2022: `ss25` only.
- Move a rule to `warnings` to make it a warning instead of an error. Remove it from `rules` or add it to `exclude_rules` to switch it off.
- Violations show as `SQLFluff (Custom)` with codes like `SS2022_101`. Old aliases (`SS19_101`, `SS22_101`) still work in config and `-- noqa`.
- Flyway sets the dialect itself from the JDBC URL (`tsql` for SQL Server), so the `.sqlfluff` files in the packs are not used.

## Test

`tools/test_flyway_rules.py` loads this folder the way Flyway does (by path, no pip) and checks every fixture from all three packs:

```powershell
python tools/build_flyway_rules.py
python tools/test_flyway_rules.py   # use a venv with sqlfluff but without the three packs installed
```

## Notes

- Group names are lower case. SQLFluff matches rule references with `fnmatch`, which is case-insensitive on Windows and case-sensitive on Linux, so `SS22` works locally but not on a Linux build agent. Use `ss19`/`ss22`/`ss25` or a code glob such as `SS2022*`.
- The code is set by overriding `code` on each class (class names stay `Rule_SSTWO_0101`, because SQLFluff does not allow digits in the plugin part of a class name). Tested on SQLFluff 4.5.0 with a path-loaded plugin. Still to confirm in a real `flyway check -code` run.
- Flyway rejects custom rule codes with reserved prefixes (`AL`, `AM`, `CP`, `CV`, `JJ`, `LT`, `RF`, `ST`, `TQ`, `RG`, and others). `SS` is not in the documented list; a rejected rule logs a warning on stderr.
- Custom rules are documented as a Flyway Teams feature.
