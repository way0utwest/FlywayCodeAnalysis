# SQL Server 2022 rules: plan

## Goal

Flag T-SQL that is new in SQL Server 2022 (16.x), so code that would not deploy to a SQL Server 2019 (15.x) or earlier server is caught as a policy violation. Source: https://learn.microsoft.com/en-us/sql/sql-server/what-s-new-in-sql-server-2022?view=sql-server-ver16 plus the per-statement and per-function pages linked from it.

This is a sibling of `SQLServer2025/` and uses the same design (see `SQLServer2025/plan.md` for the reasoning): text matching on the file with comments, strings and quoted identifiers blanked, so rules still fire after a statement the tsql dialect cannot parse. SS22 flags only 2022-new things. To target 2019 completely, run both packs: `rules = ss22,ss25` (checked to load together; use lower-case group names, matching is case-sensitive on Linux). To target 2022, run `ss25` only. For Flyway, both packs are bundled in `FlywayRules/` (see its README).

## Layout

- `pyproject.toml`: pip-installable plugin (`pip install -e SQLServer2022`).
- `.sqlfluff`: dialect `tsql`, `rules = ss22`.
- `sqlfluff_sqlserver2022/helpers.py`: copy of the 2025 mixins, plus `KEEP_QUOTED` (match inside `[brackets]`, needed for `[##MS_...##]` role names). The function matcher also now ignores `[dbo].[Fn](` (see Fixes).
- `sqlfluff_sqlserver2022/rules.py`: all rules via `_make()`.
- `tests/run_tests.py` and `tests/fixtures/{pass,fail}/`: first line `-- expect: SS22_101:2, ...` or `-- expect: none`. Each fail fixture has an unparsable statement (`CREATE JSON INDEX`) in the middle to prove later rules still fire.

Naming: SQLFluff requires `Rule_<LettersOnly>_<4 chars>`, so classes are `Rule_SSTWO_0101`, and `rules.py` overrides each class's `code` so the **reported code is `SS2022_101`**. `SS22_101` is kept as an alias and `ss22` is the group. The catalogue below uses the short `SS22_nnn` names; the reported code is the same number with `SS2022_`.

## Catalogue (all built and tested)

| Code | Detects |
|---|---|
| SS22_101 | `GREATEST`, `LEAST` |
| SS22_102 | `DATETRUNC`, `DATE_BUCKET` |
| SS22_103 | `GENERATE_SERIES` |
| SS22_104 | `JSON_OBJECT`, `JSON_ARRAY`, `JSON_PATH_EXISTS` |
| SS22_105 | `ISJSON` with a second (type) argument |
| SS22_106 | `APPROX_PERCENTILE_CONT`, `APPROX_PERCENTILE_DISC` |
| SS22_107 | `LEFT_SHIFT`, `RIGHT_SHIFT`, `BIT_COUNT`, `GET_BIT`, `SET_BIT` |
| SS22_108 | `<<` and `>>` operators |
| SS22_109 | `STRING_SPLIT` with a third (`enable_ordinal`) argument |
| SS22_110 | `LTRIM` / `RTRIM` with a second (`characters`) argument |
| SS22_111 | `TRIM(LEADING | TRAILING | BOTH ...)` |
| SS22_112 | `IGNORE NULLS` / `RESPECT NULLS` |
| SS22_113 | `WINDOW` clause |
| SS22_114 | `IS [NOT] DISTINCT FROM` |
| SS22_201 | `WAIT_AT_LOW_PRIORITY` on `CREATE INDEX` (not `ALTER INDEX`, which has it since 2014) |
| SS22_202 | `AUTO_DROP` statistics option |
| SS22_203 | `XML_COMPRESSION` |
| SS22_204 | `WAIT_AT_LOW_PRIORITY` on `DBCC SHRINKFILE` / `SHRINKDATABASE` |
| SS22_205 | `RESUMABLE = ON` on `ALTER TABLE ... ADD CONSTRAINT` |
| SS22_206 | `ORDER (...)` on `CREATE CLUSTERED COLUMNSTORE INDEX` |
| SS22_301 | `COMPATIBILITY_LEVEL` 160 or higher |
| SS22_302 | Scoped config options: `ASYNC_STATS_UPDATE_WAIT_AT_LOW_PRIORITY`, `CE_FEEDBACK`, `DOP_FEEDBACK`, `EXEC_QUERY_STATS_FOR_SCALAR_FUNCTIONS`, `FORCE_SHOWPLAN_RUNTIME_PARAMETER_COLLECTION`, `LEDGER_DIGEST_STORAGE_ENDPOINT`, `MEMORY_GRANT_FEEDBACK_PERCENTILE_GRANT`, `MEMORY_GRANT_FEEDBACK_PERSISTENCE`, `OPTIMIZED_PLAN_FORCING`, `PARAMETER_SENSITIVE_PLAN_OPTIMIZATION`, `PAUSED_RESUMABLE_INDEX_ABORT_DURATION_MINUTES` |
| SS22_303 | Query Store hints (`sp_query_store_set_hints`, `sp_query_store_clear_hints`), `query_store_query_hints`, `query_store_plan_feedback`, `query_store_query_variant`, `DISABLE_OPTIMIZED_PLAN_FORCING` |
| SS22_304 | `ALTER DATABASE ... FOR SECONDARY SET` (Query Store on secondaries) |
| SS22_305 | Ledger (`LEDGER = ON`, `LEDGER_VIEW`, `APPEND_ONLY`, `GENERATED ALWAYS AS TRANSACTION_ID/SEQUENCE_NUMBER`, ledger procs and views) |
| SS22_306 | `CREATE AVAILABILITY GROUP ... CONTAINED` |
| SS22_307 | T-SQL snapshot backup (`SUSPEND_FOR_SNAPSHOT_BACKUP`, `METADATA_ONLY`, `BACKUP GROUP/SERVER`, `dm_server_suspend_status`) |
| SS22_308 | Change feed / Synapse Link (`sp_change_feed_*`, `dm_change_feed_*`, `sp_help_change_feed*`) |
| SS22_401 | The ten `##MS_...##` fixed server roles |
| SS22_402 | `VIEW SERVER/DATABASE PERFORMANCE/SECURITY STATE`, `VIEW [ANY] PERFORMANCE/SECURITY DEFINITION`, `VIEW ANY CRYPTOGRAPHICALLY SECURED DEFINITION` |
| SS22_403 | `GRANT/DENY/REVOKE UNMASK ON ...` (schema, table, column) |
| SS22_404 | `datetime()` dynamic data masking function |
| SS22_405 | `CREATE LOGIN/USER ... FROM EXTERNAL PROVIDER` |
| SS22_406 | `FORMAT = 'PFX'` |
| SS22_407 | `BACKUP/RESTORE SYMMETRIC KEY` |
| SS22_408 | `BACKUP/RESTORE MASTER KEY ... URL` |
| SS22_501 | `s3://`, `abs://`, `adls://` locations and `IDENTITY = 'S3 Access Key'` |
| SS22_502 | `FORMAT_TYPE = DELTA` |
| SS22_503 | Backup `COMPRESSION (ALGORITHM = MS_XPRESS | QAT_DEFLATE | ZSTD)`, `HARDWARE_OFFLOAD`, `sp_configure` backup compression algorithm / hardware offload, `dm_server_accelerator_status` |

## How it was verified

Docs pages were read for every item (Applies-to lines and "introduced in 2022" wording). Items where the docs showed the feature already exists in 2019 were left out. Pages came back as the ver17 text even with `view=sql-server-ver16`, so some Applies-to lines only say "SQL Server"; those rely on the page's version range.

Not fully confirmed (the rules still follow the What's New page, but check on a real 2019 instance):

- SS22_110: the compat-160 note was read on the LTRIM page; the RTRIM page was not opened (the TRIM page calls TRAILING equivalent to `RTRIM(@string, characters)`).
- SS22_206: the What's New page lists ordered clustered columnstore as 2022, but the CREATE COLUMNSTORE INDEX syntax block with `ORDER` is headed Azure Synapse.
- SS22_204: `DBCC SHRINKDATABASE` was not opened, only `SHRINKFILE`.
- SS22_303, 305, 308: some object names (`sp_query_store_clear_hints`, `query_store_query_hints`, several change feed procs, `database_ledger_*` views, `CREATE DATABASE ... WITH LEDGER`) come from related-content links, not their own Applies-to line.
- SS22_405: `CREATE LOGIN ... FROM EXTERNAL PROVIDER` is "available for Arc-enabled SQL Server 2022"; `CREATE USER ... FROM EXTERNAL PROVIDER` also works on Azure SQL.
- SS22_501, 503: `BACKUP_OPTIONS`/`RESTORE_OPTIONS` and `LEVEL =` were left out (inconsistent or unconfirmed wording).

## Verified on a live SQL Server 2019

`tests/verify_on_2019.ps1` compiled every fixture line (`SET NOEXEC ON`, nothing executed) on SQL Server 2019 CU32 (15.0.4445.1, Linux, Developer):

| Result | Lines |
|---|---|
| Fail lines rejected by 2019 | 59 |
| Fail lines that compile cleanly (runtime-only errors) | 14 |
| Pass lines accepted by 2019 | 59 |
| Pass lines rejected by 2019 (false positives) | 0 |
| Skipped, `-- platform: windows` | 2 (`CREATE EXTERNAL FILE FORMAT`, SS22_502) |

No pass-fixture line is 2022-only, so none of the near-misses is a false positive. The 14 lines that compile cleanly are checked only when the statement runs (deferred name resolution, option names, string locations): the Query Store hints, ledger and change feed procedures and views, `GENERATE_SERIES`, `sys.LEFT_SHIFT`, the `##MS_` roles, S3 and ABS locations, the S3 credential, `sp_configure 'backup compression algorithm'`, and probably the `CREATE AVAILABILITY GROUP ... CONTAINED` line (with valid replica options the option name is no longer rejected at compile). The script probes the server catalog for the ones it can (system procedures, views and DMVs, `##MS_` roles, `sp_configure` options). A re-run confirmed 8 of the 14 as missing on 2019, leaving 6 with nothing to probe (`GENERATE_SERIES`, `sys.LEFT_SHIFT`, the S3 `BACKUP ... TO URL`, the S3 credential, the `abs://` data source, and the `CONTAINED` availability group line). Those 6 rest on the docs, not on the server.

## Platform split (Windows vs Linux)

`tests/verify_on_2019.ps1` compiles every fixture line on a live SQL Server 2019 with `SET NOEXEC ON` (nothing runs). It detects the host platform from `sys.dm_os_host_info`. A fixture line ending in `-- platform: windows` is skipped on a Linux server and reported as SKIPPED. The marker is a comment, so the SQLFluff rules ignore it. Rules are the same on both platforms; only verification differs.

Marked so far (found on SQL Server 2019 CU32 for Linux, where `CREATE EXTERNAL FILE FORMAT` fails with Msg 102 because PolyBase is not available):

| Rule | Fixture lines | Status |
|---|---|---|
| SS22_502 (`FORMAT_TYPE = DELTA`) | `fail/security_storage.sql:20`, `pass/security_storage.sql:17` | Not verified on Linux. Verify on a Windows 2019 instance with PolyBase installed. |

Other rules have not been checked for Linux support beyond this run. Add the marker to a fixture line when a Linux run shows it cannot be verified there.

## Left out on purpose

- `ALTER TABLE ... RESUME | PAUSE | ABORT`: does not exist; the docs use `ALTER INDEX ALL ON <table> ...`, which exists in 2019.
- Any `USE HINT` name: none is marked 2022 on the hints page (other than `DISABLE_OPTIMIZED_PLAN_FORCING`, covered in 303).
- Resumable `CREATE INDEX` / `ALTER INDEX` (2017/2019), `QUERY_CAPTURE_MODE = CUSTOM` and `QUERY_CAPTURE_POLICY` (2019), `CREATE EXTERNAL FILE FORMAT ... PARQUET` (2016 and later), Oracle TNS `CONNECTION_OPTIONS` (also 2019 CU19).
- `RETURNING json` on JSON functions (tied to the `json` type; not confirmed as 2022).
- `OPENROWSET(... FORMAT = 'PARQUET')` on boxed SQL Server (page not read).
- Not T-SQL, so not detectable: Azure Link, Defender/Purview, TDS 8, ADR, IQP and engine performance changes, Native Client removal, ML Services runtimes, SSMS 19.

## Known gaps

SQL inside `EXEC('...')` / `sp_executesql` strings is blanked, so not checked. A column or alias named like a new function and followed by `(` would be a false positive. `GREATEST`-style names are only flagged unqualified or `sys.`-qualified (`dbo.GREATEST(` and `[dbo].[GREATEST](` are user functions and pass).

## Fixes made to existing code

The function matcher in `SQLServer2025/helpers.py` flagged `[dbo].[REGEXP_LIKE](...)`, because it could start matching at the name just after `[`. Fixed in both packs by adding `[` to the lookbehind, with a pass fixture line in 2025.

## Open questions

- Is Azure SQL a target? Several of these features (Query Store hints, JSON_OBJECT, GREATEST, ...) exist there earlier.
- Add one more pass: run the fixtures against a real SQL Server 2019 instance to confirm each fail line errors and each pass line works.
