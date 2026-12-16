# Prompt to continue the SQL Server 2025 rules work

Paste the text below into a new Claude Code session opened in this repository.

---

Continue building the SQL Server 2025 SQLFluff rules in `SQLServer2025/`. Read `CLAUDE.md` and `SQLServer2025/plan.md` first, and update `plan.md` after you create or change rules.

## Goal

Flag T-SQL that is new in SQL Server 2025 (17.x), so code that would not deploy to SQL Server 2022 or earlier is caught as a policy violation. Source: https://learn.microsoft.com/en-us/sql/sql-server/what-s-new-in-sql-server-2025?view=sql-server-ver17

## Where things stand

- Plugin package `sqlfluff_sqlserver2025` in `SQLServer2025/`, with `.sqlfluff` (`dialect = tsql`, `rules = SS25`).
- Built and tested: SS25_101 to 107, 201 to 203, 301 to 308, 401, 501 to 506, 601, 602, 603, 604, 605, 606, 607, 608.
- Deliberately skipped: SS25_204, 507 (not detectable without type information) and 609 (no T-SQL syntax to detect). See `plan.md`.
- Not built yet: **SS25_701** (new Chinese GB18030-2022 collations) and **SS25_801/802** (deprecated items such as lightweight pooling and hot add CPU).
- Open questions in `plan.md`: whether deprecated-only items should be violations or warnings, and whether Azure SQL is a target.

## Things learned that you must keep in mind

- SQLFluff forces plugin rule classes to be named `Rule_<LettersOnly>_<4 chars>`. Ours are `Rule_SSNEW_0101` and so on, so the reported code is `SSNEW_0101`. `SS25_101` is an alias and `ss25` is the group. Shared code must be a mixin, not a `BaseRule` subclass. Add rules with the `_make()` factory in `rules.py`.
- After a statement the tsql dialect cannot parse (`||`, `CREATE JSON INDEX`, `ALTER AVAILABILITY GROUP`, `CREATE LOGIN ... OBJECT_ID`), SQLFluff leaves the rest of the batch unparsed and drops violations anchored in unparsable regions unless the crawler sets `works_on_unparsable=True`. So rules match on the file text (comments, string literals and quoted identifiers blanked) via `RawPatternMixin`. Set `KEEP_STRINGS = True` when the feature is written inside a string (for example Query Store hints).
- Put at least one unparsable statement in the middle of fixtures, so rules after it are proven to still fire.
- Tempered regex used to stay inside one statement: `(?:(?!\bCREATE\b|\bALTER\b|\bGO\b|;)[\s\S])*?`. Write regexes as raw strings and check for accidental double escaping when generating code.

## How to run and test

```powershell
python -m venv venv
./venv/Scripts/python -m pip install -e SQLServer2025
./venv/Scripts/python SQLServer2025/tests/run_tests.py
```

Each fixture in `SQLServer2025/tests/fixtures/{fail,pass}/` starts with `-- expect: SS25_101:2, ...` (code:line) or `-- expect: none`. Every rule needs a fail case and a near-miss pass case (schema-qualified user function, comment, string, a 2022-valid sibling feature).

## Next steps

1. Read the docs page for the GB18030-2022 collation names, confirm they do not exist before 2025 (the What's New page ties them to compat level 160, so check), then build SS25_701 as a text rule on the exact collation names.
2. Decide with me whether SS25_801/802 should exist and at what severity, then build them.
3. Resolve the unconfirmed items noted in `plan.md`: `PREVIEW_FEATURES` and the `READABLE_SECONDARY_*` options (summarised, not verbatim), the `WITH OBJECT_ID` conflict on the CREATE LOGIN page, and the statement forms derived from grammar for 603 and 608. If a SQL Server 2025 instance is available, run the fixtures against it.
4. Work out how to wire the plugin into Flyway code analysis (how the SQLFluff Flyway uses gets the plugin installed, how severity is set) and document it in `plan.md`.
5. Work on a branch, commit with a clear message, and open a PR to `main`.
