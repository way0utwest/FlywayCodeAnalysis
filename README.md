# Flyway code analysis: SQL Server version rules

SQLFluff rules that catch T-SQL which **will not deploy on an older SQL Server**.

Developers often work against a newer SQL Server than production runs. A script that uses `GREATEST`, `JSON_OBJECT`, `REGEXP_LIKE` or a new `ALTER DATABASE SCOPED CONFIGURATION` option works on the dev box and then fails on a 2019 or 2017 server. These rules flag that syntax at code review time, in `flyway check -code`, before the migration is deployed.

Each rule reports a violation when it finds syntax that is new in a given SQL Server version. Pick the rule packs that match your oldest production server.

| Pack | Folder | Flags T-SQL that is new in | Fails on | Reported codes |
|---|---|---|---|---|
| SS19 | `SQLServer2019/` | SQL Server 2019 (15.x) | 2017 and earlier | `SS2019_101` to `SS2019_504` |
| SS22 | `SQLServer2022/` | SQL Server 2022 (16.x) | 2019 and earlier | `SS2022_101` to `SS2022_503` |
| SS25 | `SQLServer2025/` | SQL Server 2025 (17.x) | 2022 and earlier | `SS2025_101` to `SS2025_801` |

Which packs to enable for each target server:

| Your oldest server | Enable (`rules =`) |
|---|---|
| SQL Server 2017 | `ss19,ss22,ss25` |
| SQL Server 2019 | `ss22,ss25` |
| SQL Server 2022 | `ss25` |
| SQL Server 2025 | none |

Each pack has a `plan.md` with its rule catalogue, the docs each rule was checked against, what was left out on purpose, and known gaps.

## How the rules work

- Each pack is a SQLFluff plugin. The rules match on the file text, with comments, string literals and quoted identifiers blanked out. They do not depend on SQLFluff parsing the statement, so a rule still fires after a statement the `tsql` dialect cannot parse (for example `CREATE JSON INDEX`).
- Function rules flag an unqualified call or a `sys.`-qualified call. `dbo.GREATEST(...)` is treated as your own function and is not flagged.
- Known gaps: SQL inside `EXEC('...')` or `sp_executesql` strings is not checked, and a column or alias named like a new function followed by `(` can be a false positive.
- Reported codes look like `SS2022_101`. The short aliases `SS22_101` still work in config and `-- noqa` comments. Class names are `Rule_SSTWO_0101` and similar, because SQLFluff does not allow digits in a plugin's class-name prefix; each pack overrides `code` to get the readable form.

## Repo layout

```
SQLServer2019/    SS19 pack: plugin, fixtures, plan.md, verify_on_2017.ps1
SQLServer2022/    SS22 pack: plugin, fixtures, plan.md, verify_on_2019.ps1
SQLServer2025/    SS25 pack: plugin, fixtures, plan.md, verify_collations.ps1
FlywayRules/      One plugin folder for Flyway that wraps all three packs
tools/            build_flyway_rules.py, test_flyway_rules.py
```

Each fixture file in `tests/fixtures/{fail,pass}/` starts with `-- expect: SS2022_101:2, ...` (code:line) or `-- expect: none`. Fail fixtures hold the new syntax. Pass fixtures hold near-misses that are valid on the older version (comments, strings, your own functions, older-version siblings of the feature).

## Setting up Flyway

Flyway runs the rules through `flyway check -code`. It takes one custom-rules folder, so `FlywayRules/` wraps all three packs.

Requirements:

- A Flyway edition that supports custom SQLFluff rules. The Flyway docs list the `check.sqlfluffCustomRulesPath` feature under Flyway Teams, and the bundled Redgate SQLFluff under Enterprise.
- Python 3.9 or later wherever you build `FlywayRules/` (the build script uses only the standard library).

### 1. Build `FlywayRules/`

```powershell
python tools/build_flyway_rules.py
```

This copies the three packs into `FlywayRules/ss19/`, `ss22/` and `ss25/` (git-ignored). Re-run it after any change to a pack.

### 2. Point Flyway at it and at a rules config

In your project's `flyway.toml`:

```toml
[flyway.check]
sqlfluffCustomRulesPath = "E:/Documents/git/FlywayCodeAnalysis/FlywayRules"
rulesConfig = "sqlfluff.cfg"
```

Flyway uses at most one SQLFluff config file and never merges files. When `rulesConfig` is set, that file is used alone, and local `.sqlfluff` files (including the ones inside the packs) are ignored. Flyway also sets the dialect itself from the JDBC URL (`tsql` for SQL Server), so a `dialect =` line in the config has no effect.

### 3. Create `sqlfluff.cfg`

Copy Flyway's default `conf/sqlfluff.cfg` (in the Flyway install folder) into your project, then add the rule groups for your target to `rules`. Use lower-case group names:

```ini
[sqlfluff]
rules = ambiguous,convention,structure,RG01,ss19,ss22,ss25
```

The example targets SQL Server 2017. Use the table above to choose. SQLFluff matches rule references with `fnmatch`, which is case-insensitive on Windows and case-sensitive on Linux, so `SS22` works on a Windows laptop and fails on a Linux build agent. A code glob such as `SS2022*` also works.

Redgate recommends listing the rules you want in `rules` rather than using `exclude_rules`, so new rules are not switched on by surprise.

### 4. Choose a severity

By default a violation is an error. Whether Flyway fails the run is controlled by `check.code.failOnError`.

| Severity | How |
|---|---|
| Error | List the rule or group in `rules` |
| Warning | Also list it in `[sqlfluff] warnings = ...`, for example `warnings = SS2025_801` |
| Off | Leave it out of `rules`, or add it to `exclude_rules` |

To suppress one violation in a script, use SQLFluff's `-- noqa: SS2022_101` comment. Flyway reports `noqa` use as a warning by default (`check.code.noqaSeverity`).

### 5. Run it

```powershell
flyway check -code
```

Custom rule violations appear as their own `SQLFluff (Custom)` row in the summary table, and in JSON/SARIF output with `ruleSource: "custom"`.

You can also pass the settings on the command line instead of `flyway.toml`:

```powershell
flyway check -code -check.sqlfluffCustomRulesPath="E:/Documents/git/FlywayCodeAnalysis/FlywayRules" -check.rulesConfig="sqlfluff.cfg"
```

If the custom-rules path is wrong, `check -code` aborts with a clear error rather than running without the rules. If a rule code is rejected for a reserved prefix, Flyway logs a warning on stderr. `SS` is not in Flyway's documented reserved list.

### Using it in a pipeline

Run two things in CI: the rule tests (only needed when a pack changes) and the Flyway code analysis (on every change to migrations). A sketch, using GitHub Actions syntax. Adapt it to your CI and to however Flyway is installed on your runners:

```yaml
jobs:
  rule-tests:
    # Run when the rules change
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with: { python-version: "3.10" }
      - run: |
          pip install sqlfluff==4.5.0
          pip install -e SQLServer2019 -e SQLServer2022 -e SQLServer2025
          python SQLServer2019/tests/run_tests.py
          python SQLServer2022/tests/run_tests.py
          python SQLServer2025/tests/run_tests.py

  code-analysis:
    # Run on every pull request that touches migrations
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with: { python-version: "3.10" }
      - run: python tools/build_flyway_rules.py
      # Flyway CLI must be available on the runner
      - run: flyway check -code -check.code.failOnError=true
```

Notes for the pipeline:

- Use lower-case `ss19,ss22,ss25` in `sqlfluff.cfg` because Linux agents match groups case-sensitively.
- Pin SQLFluff to the version Flyway bundles (4.5.0 on the machine this was developed on) when running the rule tests, so the tests exercise the same parser.
- The wrapper test (`tools/test_flyway_rules.py`) is worth adding to `rule-tests` too. It needs a venv with `sqlfluff` but without the three packs installed, or the rules load twice.

### Status

The packs and the `FlywayRules/` wrapper pass their tests on SQLFluff 4.5.0 and load from a folder by path. A full `flyway check -code` run against Flyway's own bundled SQLFluff has not been done yet. That is the last open check.

## Running the tests

There are three kinds of test. The first two run anywhere. The third needs a SQL Server.

### One-time setup

Use a virtual environment outside the repo:

```powershell
python -m venv E:\venvs\flyway-sqlfluff
E:\venvs\flyway-sqlfluff\Scripts\python -m pip install sqlfluff==4.5.0
E:\venvs\flyway-sqlfluff\Scripts\python -m pip install -e SQLServer2019 -e SQLServer2022 -e SQLServer2025
```

On Linux the interpreter is `bin/python` instead of `Scripts\python`. Flyway's bundled SQLFluff is 4.5.0 here; the rules need `sqlfluff>=3.0`.

### 1. Unit tests per version (no server needed)

Each lints its own fixtures and compares the violations with the `-- expect:` line. Prints `PASS` or `FAIL` per fixture, exit code 1 on any failure:

```powershell
# SS19: flags T-SQL new in 2019 (fails on 2017)
E:\venvs\flyway-sqlfluff\Scripts\python SQLServer2019\tests\run_tests.py

# SS22: flags T-SQL new in 2022 (fails on 2019)
E:\venvs\flyway-sqlfluff\Scripts\python SQLServer2022\tests\run_tests.py

# SS25: flags T-SQL new in 2025 (fails on 2022)
E:\venvs\flyway-sqlfluff\Scripts\python SQLServer2025\tests\run_tests.py
```

### 2. Flyway wrapper test (no server needed)

Loads `FlywayRules/` by path, the way Flyway does, and checks every fixture from all three packs with all three rule sets enabled. Use a venv with `sqlfluff` but **without** the packs installed:

```powershell
python -m venv E:\venvs\flyway-wrapper
E:\venvs\flyway-wrapper\Scripts\python -m pip install sqlfluff==4.5.0

python tools\build_flyway_rules.py
E:\venvs\flyway-wrapper\Scripts\python tools\test_flyway_rules.py
```

### 3. Compile check on a live server (the real proof)

The unit tests prove the rules match the fixtures. These scripts prove the fixtures are right: each fail line really is rejected by the older server, and each pass line really is accepted. They send every fixture line with `SET NOEXEC ON`, so statements are compiled and never run. They create a scratch database (`zz_ss22_fixture_check` or `zz_ss19_fixture_check`) and drop it at the end, so use a dev instance. Run them from Windows PowerShell 5.1 (they use `System.Data.SqlClient`). Quote the server name if it has a port.

| Pack | Script | Run it against |
|---|---|---|
| SS19 | `SQLServer2019/tests/verify_on_2017.ps1` | SQL Server 2017 |
| SS22 | `SQLServer2022/tests/verify_on_2019.ps1` | SQL Server 2019 |
| SS25 | `SQLServer2025/tests/verify_collations.ps1` | SQL Server 2025, then 2022 (checks only the `_160` collations; there is no full compile check for SS25 yet) |

```powershell
.\SQLServer2022\tests\verify_on_2019.ps1 -Server 'localhost,1433' -User <sqluser>
# or Windows auth
.\SQLServer2022\tests\verify_on_2019.ps1 -Server 'localhost' -Integrated
```

How to read the result:

| Line | Meaning |
|---|---|
| `REJECTED` | A fail line the older server refused. Good. |
| `CONFIRMED` | A fail line that compiled, but the catalog shows the procedure, view, role or `sp_configure` option it names is missing on this server. Good. |
| `ACCEPTED` | A pass line the older server took. Good. |
| `FALSE POSITIVE` | A pass line the older server refused. A real problem, and the script exits 1. |
| `NOT REJECTED AT COMPILE` | A fail line that compiled and has nothing to probe. Some features are only refused when the statement runs. Check these by hand against the docs. |
| `SKIPPED (windows-only)` | A line marked `-- platform: windows`, skipped on a Linux server (for example `CREATE EXTERNAL FILE FORMAT`, which needs PolyBase). |

The SS22 pack was last run on SQL Server 2019 CU32 (Linux): 59 fail lines rejected, 8 confirmed by probe, 6 not rejected (checked against the docs), 59 pass lines accepted, 0 false positives, 2 skipped. The SS19 compile check has not been run yet.

## Adding or changing a rule

1. Read the relevant docs page and confirm the feature is new in that version (the "Applies to" line, or wording like "Starting with SQL Server 2019").
2. Add the rule to the pack's `rules.py` with `_make()`.
3. Add a fail fixture line and a near-miss pass fixture line, and put at least one unparsable statement in the middle of the fail fixture so rules after it are proven to still fire.
4. Run the unit tests, then the compile check on a real older server.
5. Update the pack's `plan.md`, then re-run `python tools/build_flyway_rules.py`.
