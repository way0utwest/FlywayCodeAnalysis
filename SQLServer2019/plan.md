# SQL Server 2019 rules: plan

## Goal

Flag T-SQL that is new in SQL Server 2019 (15.x), so code that would not deploy to a SQL Server 2017 (14.x) or earlier server is caught as a policy violation. Source: https://learn.microsoft.com/en-us/sql/sql-server/what-s-new-in-sql-server-2019 plus the per-statement and per-function pages linked from it.

Sibling of `SQLServer2022/` and `SQLServer2025/`, same design (see `SQLServer2025/plan.md`): text matching on the file with comments, strings and quoted identifiers blanked, so rules still fire after a statement the tsql dialect cannot parse. SS19 flags only 2019-new things. To target 2017 completely run all three packs: `rules = ss19,ss22,ss25`. To target 2019, drop `ss19`.

## Layout

- `pyproject.toml`: pip-installable plugin (`pip install -e SQLServer2019`).
- `.sqlfluff`: dialect `tsql`, `rules = ss19` (lower case: SQLFluff matches groups with `fnmatch`, which is case-sensitive on Linux).
- `sqlfluff_sqlserver2019/helpers.py`: copy of the 2022 mixins.
- `sqlfluff_sqlserver2019/rules.py`: all rules via `_make()`.
- `tests/run_tests.py` and `tests/fixtures/{fail,pass}/`: first line `-- expect: SS2019_101:2, ...` or `-- expect: none`. Each fail fixture has an unparsable statement (`CREATE JSON INDEX`) in the middle to prove later rules still fire.
- `tests/verify_on_2017.ps1`: compiles every fixture line on a live SQL Server 2017 with `SET NOEXEC ON` (nothing runs). Same behaviour as `SQLServer2022/tests/verify_on_2019.ps1`, including the `-- platform: windows` marker.

Naming: classes are `Rule_SSNINE_0101` (SQLFluff does not allow digits in the plugin part), and `rules.py` overrides `code` so the **reported code is `SS2019_101`**. `SS19_101` is kept as an alias and `ss19` is the group. The catalogue uses the short `SS19_nnn` names.

## Catalogue (built; unit tests pass, not yet run on a 2017 instance)

| Code | Detects | Source check |
|---|---|---|
| SS19_101 | `APPROX_COUNT_DISTINCT` | "Applies to: SQL Server 2019 (15.x)" |
| SS19_102 | SQL Graph `SHORTEST_PATH`, `LAST_NODE`, `FOR PATH`, `GRAPH PATH` | MATCH page: SHORTEST_PATH "Introduced in SQL Server 2019"; the other three are part of the same syntax (derived) |
| SS19_103 | Graph edge constraints `CONSTRAINT x CONNECTION (a TO b)` | Edge constraints page: 2019 and later |
| SS19_201 | `OPTIMIZE_FOR_SEQUENTIAL_KEY` | CREATE INDEX page: 2019 |
| SS19_202 | `RESUMABLE = ON` on `CREATE INDEX` (not `ALTER INDEX ... REBUILD`, which is 2017) | CREATE INDEX page: 2019 |
| SS19_203 | `ONLINE = ON` on `CREATE CLUSTERED COLUMNSTORE INDEX` | CREATE COLUMNSTORE INDEX version table: clustered 2019, nonclustered 2017 |
| SS19_204 | Accelerated database recovery: `ACCELERATED_DATABASE_RECOVERY`, `PERSISTENT_VERSION_STORE_FILEGROUP`, `sys.dm_tran_persistent_version_store_stats`, `sys.dm_tran_aborted_transactions` | ALTER DATABASE SET options and DMV pages: 2019 |
| SS19_301 | `COMPATIBILITY_LEVEL = 150` | Compatibility level table: 2017 tops out at 140 |
| SS19_302 | 16 scoped configuration options: `ACCELERATED_PLAN_FORCING`, `BATCH_MODE_ADAPTIVE_JOINS`, `BATCH_MODE_MEMORY_GRANT_FEEDBACK`, `BATCH_MODE_ON_ROWSTORE`, `DEFERRED_COMPILATION_TV`, `ELEVATE_ONLINE`, `ELEVATE_RESUMABLE`, `INTERLEAVED_EXECUTION_TVF`, `ISOLATE_SECURITY_POLICY_CARDINALITY`, `GLOBAL_TEMPORARY_TABLE_AUTO_DROP`, `LAST_QUERY_PLAN_STATS`, `LIGHTWEIGHT_QUERY_PROFILING`, `OPTIMIZE_FOR_AD_HOC_WORKLOADS`, `ROW_MODE_MEMORY_GRANT_FEEDBACK`, `TSQL_SCALAR_UDF_INLINING`, `VERBOSE_TRUNCATION_WARNINGS` | Scoped configuration page: each is Applies-to 2019 |
| SS19_303 | `CLEAR PROCEDURE_CACHE <plan_handle>` | Scoped configuration page: plan handle form is 2019 |
| SS19_304 | Query Store `QUERY_CAPTURE_MODE = CUSTOM`, `QUERY_CAPTURE_POLICY` | ALTER DATABASE SET options: 2019 |
| SS19_305 | `sys.dm_exec_query_plan_stats`, `sys.dm_db_page_info`, `sys.fn_PageResCracker` | Each page: 2019 |
| SS19_306 | `INLINE = ON | OFF` function option | CREATE FUNCTION page: 2019 |
| SS19_307 | `USE HINT` names `DISABLE_DEFERRED_COMPILATION_TV`, `DISABLE_ROW_MODE_MEMORY_GRANT_FEEDBACK`, `DISABLE_TSQL_SCALAR_UDF_INLINING` | Hints page gives no version per hint; included because each belongs to a feature new in 2019 |
| SS19_308 | Fractional `REQUEST_MAX_MEMORY_GRANT_PERCENT` | CREATE WORKLOAD GROUP page: "Starting with SQL Server 2019 (15.x), the value can be fractional" |
| SS19_309 | `ALTER SERVER CONFIGURATION SET MEMORY_OPTIMIZED ...` (`TEMPDB_METADATA`, `HYBRID_BUFFER_POOL`) | ALTER SERVER CONFIGURATION page: 2019 |
| SS19_401 | `ADD` / `DROP SENSITIVITY CLASSIFICATION`, `sys.sensitivity_classifications` | Both statement pages: 2019. The view page gives no version number (flagged because the statements are 2019) |
| SS19_402 | UTF-8 collations after `COLLATE` (`..._UTF8`) | Collation page: "SQL Server 2019 (15.x) introduces an additional option for UTF-8 encoding" |
| SS19_501 | AG `READ_WRITE_ROUTING_URL` | CREATE AVAILABILITY GROUP page: 2019. The 2025 pack also flags `= NONE` |
| SS19_502 | `EXTERNAL LANGUAGE` DDL and grants, `sys.external_languages`, `sys.external_language_files` | CREATE / ALTER / DROP EXTERNAL LANGUAGE pages: 2019 |
| SS19_503 | `@language = N'Java'` (anything but R/Python) in `sp_execute_external_script`; `CREATE EXTERNAL LIBRARY` with a non-R/Python `LANGUAGE` or a `PLATFORM` clause | Both pages: the 2017 text allows R only (library) / R and Python (script) |
| SS19_504 | PolyBase `LOCATION = 'sqlserver://' / 'oracle://' / 'teradata://' / 'mongodb://' / 'odbc://'`, `CONNECTION_OPTIONS`, `PUSHDOWN` | CREATE EXTERNAL DATA SOURCE page: each "Starting with SQL Server 2019" |

## Left out on purpose

- Not T-SQL, or not detectable from scripts: Big Data Clusters, intelligent query processing (batch mode on rowstore, row mode memory grant feedback, deferred compilation run by default at compat level 150), hybrid buffer pool hardware, Linux features (replication, MSDTC, CDC), container changes, setup options, ADR behaviour, Always Encrypted with enclaves (the CREATE COLUMN MASTER KEY page gives "2016 and later" for `ENCLAVE_COMPUTATIONS`, so no 2019 version information), new spatial SRIDs 7843/7844, verbose truncation message 2628, Query Store plan forcing for cursors.
- `ALTER INDEX ... REBUILD WITH (ONLINE = ON)` on a clustered columnstore index (also 2019) cannot be detected without index types.
- `@input_data_1_order_by_columns` and `@input_data_1_partition_by_columns` on `sp_execute_external_script` look 2019-new (absent from the 2017 syntax block) but the page does not say so outright.
- `sys.dm_os_memory_health_history` is 2025, not 2019.
- `DISABLE_BATCH_MODE_ADAPTIVE_JOINS`, `DISABLE_BATCH_MODE_MEMORY_GRANT_FEEDBACK`, `DISABLE_INTERLEAVED_EXECUTION_TVF`: tied to 2017 features, no per-hint version on the page.

## Known gaps

SQL inside `EXEC('...')` / `sp_executesql` strings is blanked (except in the rules that keep strings: 307, 503, 504), so it is not checked. A column or alias named like a new object followed by a word boundary (for example an alias `accelerated_database_recovery`) would be a false positive. `APPROX_COUNT_DISTINCT`-style names are only flagged unqualified or `sys.`-qualified. Bracketed collation names (`COLLATE [..._UTF8]`) are blanked and not checked.

## Open questions

- Run `tests/verify_on_2017.ps1` against a real SQL Server 2017 instance (a Windows one for the PolyBase, external language and library lines). It has not been run yet.
- Is Azure SQL a target? Most of these features exist there earlier.
