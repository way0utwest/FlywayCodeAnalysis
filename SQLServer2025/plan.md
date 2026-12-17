# SQL Server 2025 rules: plan

## Goal

Flag T-SQL that is new in SQL Server 2025 (17.x) so it is caught before deployment to a SQL Server 2022 or earlier target. Every rule here reports a **policy violation** when it matches. Teams that really are targeting 2025 simply don't enable the pack.

Source: https://learn.microsoft.com/en-us/sql/sql-server/what-s-new-in-sql-server-2025?view=sql-server-ver17 plus the linked breaking-changes, JSON, vector, regex and scoped-configuration pages.

## Status

Built so far: plugin scaffold, shared helpers, and families 100 to 800 (see Done). Skipped: 204, 507, 609, 802.

### Layout
- `pyproject.toml`: pip-installable plugin (`pip install -e .` from this folder; SQLFluff finds it through the `sqlfluff` entry point). Flyway's SQLFluff must have it installed.
- `.sqlfluff`: dialect `tsql`, `rules = ss25`, so only these rules run.
- `sqlfluff_sqlserver2025/helpers.py`: three mixins. `RawPatternMixin` matches a regex on the file text. `NewFunctionMixin` builds on it to flag calls to a named set of functions (unqualified or `sys.` only; `dbo.REGEXP_LIKE` is ignored; case-insensitive; `[brackets]` ignored; a `CREATE FUNCTION NAME(` definition is ignored). `NewDataTypeMixin` checks parsed `data_type` nodes and also scans unparsable regions with a few text patterns.
- `sqlfluff_sqlserver2025/rules.py`: the regex rules are explicit classes; the later families use a `_make()` factory (one call per rule with the docstring text, base mixin and attributes).
- `tests/run_tests.py` and `tests/fixtures/{pass,fail}/*.sql`: each fixture's first line is `-- expect: SS25_101:2, ...` (code:line) or `-- expect: none`. Run `python tests/run_tests.py`.

### Naming (SQLFluff constraint)
SQLFluff forces plugin rule classes to be `Rule_<LettersOnly>_<4 chars>` and derives the rule code from the class name, so a class cannot be called `Rule_SS2025_0101` (it would parse as code `SS20`). Classes stay `Rule_SSNEW_0101`, and `rules.py` overrides each class's `code` at the bottom of the file, so the **reported code is `SS2025_101`** (family digit plus two-digit index). Tested on SQLFluff 4.5.0. `SS25_101` is kept as an alias and `ss25` is the group. The catalogue below uses the short `SS25_nnn` names; the reported code is the same number with `SS2025_`. Select with `rules = ss25` (group). Use the lower-case group name: SQLFluff matches with `fnmatch`, which is case-sensitive on Linux. Helper base classes must be mixins, because SQLFluff enforces the naming on every `BaseRule` subclass.

### Design change from the spike: text matching, not parse-based
The spike showed which syntax parses, but building the rules showed a bigger problem. After a statement the dialect cannot parse (for example `CREATE JSON INDEX` or `||`), SQLFluff leaves the **rest of the batch unparsed**, and it also drops any violation anchored inside an unparsable region unless the crawler sets `works_on_unparsable=True`. A parse-based rule would silently miss everything after the first unparsable 2025 statement in a file. So all function and statement rules match on the file text with comments, string literals and quoted identifiers blanked, and run on unparsable regions. Only the data-type rules still use the parse tree, with a text fallback inside unparsable regions. Cost: no scoping by parse context, so a bare column or alias named like a new function followed by `(` would be flagged.

### Done
| Rule | Status |
|---|---|
| SS25_101 to 107 (REGEXP_*) | Done, tested (schema-qualified, bracketed, lower-case, TVF in FROM, string and comment text ignored) |
| SS25_201 json type, 202 CREATE JSON INDEX, 203 JSON_OBJECTAGG/ARRAYAGG | Done, tested |
| SS25_301 VECTOR type, 302 VECTOR_* functions, 303 CREATE VECTOR INDEX / sys.vector_indexes, 304 EXTERNAL MODEL, 305 AI_GENERATE_*, 306 sp_invoke_external_rest_endpoint | Done, tested |
| SS25_308 VECTOR_SEARCH (split out of 302 because it is preview and has its own syntax) | Done, tested |
| SS25_401 fuzzy matching functions | Done, tested |
| SS25_501 PRODUCT, 502 CURRENT_DATE, 503 UNISTR, 504 BASE64_*, 505 `\|\|`, 506 two-argument SUBSTRING | Done, tested |
| SS25_602 scoped configuration options, 604 `WITH OBJECT_ID` on CREATE LOGIN/USER | Done, tested. Docs checked: `FULLTEXT_INDEX_VERSION`, `OPTIMIZED_SP_EXECUTESQL`, `OPTIONAL_PARAMETER_OPTIMIZATION` and `OBJECT_ID` are stated as 2025 (17.x) in the Applies-to lines. `PREVIEW_FEATURES` and the two `READABLE_SECONDARY_*` options came from a summarised part of the page and are not confirmed verbatim. The CREATE LOGIN page also says "`WITH OBJECT_ID` is not supported for SQL Server" in its Azure SQL Database note, which conflicts with its own 2025 Applies-to line; the rule follows the Applies-to line, so confirm on a real 2025 instance. Azure-only options (`ALLOW_STALE_VECTOR_INDEX`, `ALLOW_BUILTIN_TVF_IN_ALL_COMPAT_LEVELS`, `TIME_ZONE`) are not flagged. |
| SS25_601 ABORT_QUERY_EXECUTION hint, 603 availability group `REMOVE IP` / routing URL `= NONE`, 605 ZSTD backup compression, 606 ordered nonclustered columnstore, 607 change event streaming, 608 `MAX_DURATION` on event sessions | Done, tested. Syntax checked against the docs. Notes: (601) the hint is written inside a string (`@query_hints = N'OPTION (USE HINT (''ABORT_QUERY_EXECUTION''))'`), so this rule matches inside string literals (new `KEEP_STRINGS` option) but still ignores comments; the hint also exists on Azure SQL. (603) `READ_ONLY_ROUTING_LIST = NONE` is not new and is not flagged; the REMOVE IP and `= NONE` statement forms in the fixtures are derived from the grammar, not from page examples. (605) The `ALGORITHM` and `LEVEL` options exist in 2022, only ZSTD is new; also flags `sp_configure 'backup compression algorithm', 3` (ZSTD default). (606) ORDER on a clustered columnstore index is 2022 and is not flagged. (607) Covers the `sp_*_change_event_stream*` procedures, the older `*_event_stream_group` names, and `dm_change_event_stream_*`; the docs say the new names need 2025 CU8, so the older names are flagged too. (608) The `MAX_DURATION` fixtures are derived from the grammar, not from a page example. |
| SS25_701 Chinese `_160` collations after `COLLATE` | Done, tested. Verified on a SQL Server 2025 instance with `tests/verify_collations.ps1`: `sys.fn_helpcollations()` lists exactly 32 `_160` collations, all `Chinese_Simplified_Pinyin_160_*` or `Chinese_Simplified_Stroke_Order_160_*` (all `_SC_UTF8`). The docs list no names, so the rule matches any `COLLATE <name>_160_<suffix>`. Fixtures use real names. Also verified on a SQL Server 2022 instance with the same script: zero `_160` collations listed, and `COLLATE Chinese_Simplified_Pinyin_160_CI_AS_SC_UTF8` is rejected with "Invalid collation". Bracketed collation names are blanked, so not checked. |
| SS25_801 `sp_configure 'lightweight pooling'` | Done, tested. Deprecated only, so it still deploys on 2022: it is a policy choice (open question below). A plugin rule cannot set severity itself; set it in the Flyway/SQLFluff config. |
| SS25_802 Hot add CPU / legacy word breakers | Skipped: Hot add CPU is hardware/OS behaviour with no T-SQL to detect, and word breakers are not detectable statically. |
| SS25_609 BACKUP TO URL immutable blob | Skipped: there is no T-SQL syntax to detect. Immutability is configured on the Azure container, and the backup statement is the ordinary `BACKUP ... TO URL`. |
| SS25_204 `.modify(` on json, SS25_507 bigint DATEADD | Skipped: not reliably detectable without type information |

Tested with fixtures that put unparsable statements in the middle of a file, so the rules after them still fire. Known gaps: SQL inside `EXEC('...')` or `sp_executesql` strings is blanked, so it is not checked; a column or alias named like a new function and followed by `(` would be a false positive.


## Verification caveats (read before implementing)

- The What's New page gives no compat-level gate for any syntax. JSON, VECTOR and REGEXP_* are documented as available under all compat levels. So rules must not depend on compat level 170. The only 170 item found is the default of `OPTIONAL_PARAMETER_OPTIMIZATION`, which is not syntax.
- Per-function pages for items marked "syntax unverified" below were not read. Read the page and test against a real 2025 instance before writing the pattern.
- Not confirmed: `RETURNING` clause on JSON functions (not on the page, so no rule), whether `DATETRUNC` is new (it is only mentioned as a performance change, so no rule), and the `DOP_FEEDBACK` default (sources conflict, and it is a default, so no rule).
- Preview features (need `PREVIEW_FEATURES = ON`) are flagged too, since they fail on older servers just the same.

## Approach

SQLFluff's tsql dialect may not parse new 2025 syntax, so many statements will appear as `unparsable` sections. Two rule styles:

1. **Parse-based (`BaseRule` with segment crawling)** for things the dialect already parses as generic function calls or data types, such as `REGEXP_LIKE(...)` (function name match) and `VECTOR(3)` (data type).
2. **Raw-text/token-based** (regex over `raw` after stripping comments and string literals) for syntax the dialect cannot parse, such as `CREATE VECTOR INDEX`, `CREATE EXTERNAL MODEL` and `||`.

Shared design:

- One Python plugin package per version folder with a common helper that (a) ignores comments and string literals, (b) matches case-insensitively, and (c) handles `schema.`/bracket-quoted names, so `[dbo].[REGEXP_LIKE]` user-defined functions are not flagged when schema-qualified. Name collision with user functions is the main false-positive risk. For function rules, flag only unqualified names or `sys.`-qualified names, and say so in the rule description.
- Rule codes: `SS25_nnn`, grouped by hundreds per category. Each rule reports one violation per occurrence with a message naming the feature and the minimum version, for example "REGEXP_LIKE requires SQL Server 2025 (17.x)".
- Each rule gets a test fixture pair (`pass` and `fail` .sql) plus an expected-violations YAML.
- Config: one `.sqlfluff` file that enables only the `SS25` rules, so Flyway can run them as a separate pass.

## Spike results (SQLFluff 4.6.0, tsql dialect)

One sample per syntax parsed with `Linter(dialect="tsql")`. Checked for `unparsable` nodes and for the node type produced. Samples for the unverified-syntax features are my best guess, so "parses" means "parses as written", not "syntax is correct".

**Parses, so parse-based rules (segment crawl) work:**
- Function calls arrive as a `function` node with `function_name_identifier`: all `REGEXP_*` (including the two TVFs in `FROM`), `JSON_OBJECTAGG`, `JSON_ARRAYAGG`, `VECTOR_DISTANCE`, `AI_GENERATE_EMBEDDINGS`, `EDIT_DISTANCE`, `JARO_WINKLER_*`, `PRODUCT`, `UNISTR`, `BASE64_*`, `SUBSTRING`.
- `CURRENT_DATE` parses as a `bare_function`.
- `json` and `VECTOR(n, type)` parse in a `data_type` node (column, `DECLARE`, `CAST`).
- `CREATE EXTERNAL MODEL` has its own statement type, `create_external_model_statement`.
- `EXEC sp_invoke_external_rest_endpoint` parses as a normal `EXEC`.
- `ALTER DATABASE SCOPED CONFIGURATION`, `BACKUP ... COMPRESSION (ALGORITHM = ZSTD)` and `CREATE NONCLUSTERED COLUMNSTORE INDEX ... ORDER (...)` parse, but the option names and values are generic keywords, so rules should inspect the text of the node.
- `CREATE USER ... WITH OBJECT_ID` parses.

**Unparsable, so these need raw-text rules:**
- `CREATE JSON INDEX`
- `CREATE VECTOR INDEX`
- `VECTOR_SEARCH(TABLE = ..., COLUMN = ...)` (the named-argument syntax)
- `||` concatenation
- `CREATE LOGIN ... WITH OBJECT_ID`
- `ALTER AVAILABILITY GROUP ...` in general (the whole statement is unparsable, even with 2022-valid options), so SS25_603 must be raw-text.

**Consequences:**
- Most rules (about 30 of 40) can be parse-based. Raw-text rules are needed for roughly 7: SS25_202, 303, 302 (`VECTOR_SEARCH` only), 505, 603, 604 (login half) and any statement the dialect later changes.
- Unparsable sections also hide everything inside them from other parse-based rules. A file with one unparsable statement still gets its other statements checked, since SQLFluff isolates the failure per statement. Confirm this on a multi-statement file when building the harness.
- Because `||` and several statements produce SQLFluff's own parse errors (PRS), a team running the rules will see those PRS errors as well as ours. Decide whether the SS25 config should suppress PRS, or leave them in, since they are also a (noisy) signal.
- DDL inside dynamic SQL strings (`EXEC('...')`, `sp_executesql`) is not parsed. Document this as a known gap, or add an opt-in raw-text scan of string literals.
- Samples for 2022-valid syntax (`DATETRUNC`, `GREATEST`) parse fine, so the dialect is not rejecting 2022 features by mistake.
- `SS25_506` (`SUBSTRING` with two arguments) is doable: the function node exposes its argument expressions, so counting commas at the top level of `function_contents` works.
- Not yet tested: the correct `ALTER AVAILABILITY GROUP ... REMOVE IP` and Query Store hint syntax (my sample for the latter was a plain `EXEC` with a string, which hides the hint inside a literal; that rule needs a string-literal scan). Both depend on reading their docs pages.

Spike scripts are throwaway and live outside the repo.

## Rule catalogue

### 100: Regular expressions (explicitly unavailable in 2022 and earlier)
| Code | Detects |
|---|---|
| SS25_101 | `REGEXP_LIKE` |
| SS25_102 | `REGEXP_REPLACE` |
| SS25_103 | `REGEXP_SUBSTR` |
| SS25_104 | `REGEXP_INSTR` |
| SS25_105 | `REGEXP_COUNT` |
| SS25_106 | `REGEXP_MATCHES` (TVF) |
| SS25_107 | `REGEXP_SPLIT_TO_TABLE` (TVF) |

Could be one rule with a function list. Recommended: **one rule, one list**, with the list in the message. Same for other families below. The table is kept per-feature for coverage tracking.

### 200: JSON
| Code | Detects |
|---|---|
| SS25_201 | `json` data type in column, variable, parameter or `CAST/CONVERT` |
| SS25_202 | `CREATE JSON INDEX` (raw-text) |
| SS25_203 | `JSON_OBJECTAGG`, `JSON_ARRAYAGG` (syntax unverified) |
| SS25_204 | `.modify(` method on a json column (hard to detect without types; low confidence, likely skip or warn only) |

Note `json` as a type name must be matched only where a data type is expected, not as a column or alias name.

### 300: Vectors and AI
| Code | Detects |
|---|---|
| SS25_301 | `VECTOR(n[, type])` data type |
| SS25_302 | `VECTOR_DISTANCE`, `VECTOR_NORM`, `VECTOR_NORMALIZE`, `VECTORPROPERTY`, `VECTOR_SEARCH` (preview) |
| SS25_303 | `CREATE VECTOR INDEX` (preview, raw-text) and `sys.vector_indexes` |
| SS25_304 | `CREATE/ALTER/DROP EXTERNAL MODEL` (raw-text) |
| SS25_305 | `AI_GENERATE_EMBEDDINGS`, `AI_GENERATE_CHUNKS` |
| SS25_306 | `sp_invoke_external_rest_endpoint` |

### 400: Fuzzy string matching
| Code | Detects |
|---|---|
| SS25_401 | `EDIT_DISTANCE`, `EDIT_DISTANCE_SIMILARITY`, `JARO_WINKLER_DISTANCE`, `JARO_WINKLER_SIMILARITY` |

### 500: Other new or changed functions and operators
| Code | Detects |
|---|---|
| SS25_501 | `PRODUCT(` aggregate |
| SS25_502 | `CURRENT_DATE` |
| SS25_503 | `UNISTR` |
| SS25_504 | `BASE64_ENCODE`, `BASE64_DECODE` |
| SS25_505 | `||` string concatenation operator (in 2022 `|` is bitwise OR, so `||` is a syntax error) |
| SS25_506 | `SUBSTRING` with only two arguments (length now optional) |
| SS25_507 | `DATEADD` with a bigint number argument (only detectable for literals above 2147483647; otherwise skip) |

SS25_506 needs argument counting at the parse level. SS25_507 is low value and may only cover literals.

### 600: Statements, hints and options
| Code | Detects |
|---|---|
| SS25_601 | `OPTION (USE HINT...)`/Query Store hint `ABORT_QUERY_EXECUTION` |
| SS25_602 | `ALTER DATABASE SCOPED CONFIGURATION SET` of `FULLTEXT_INDEX_VERSION`, `OPTIMIZED_SP_EXECUTESQL`, `OPTIONAL_PARAMETER_OPTIMIZATION`, `PREVIEW_FEATURES`, `READABLE_SECONDARY_TEMPORARY_STATS_AUTO_CREATE`, `READABLE_SECONDARY_TEMPORARY_STATS_AUTO_UPDATE` (check each Applies-to line first) |
| SS25_603 | `ALTER AVAILABILITY GROUP ... REMOVE IP`, and `READ_ONLY_ROUTING_URL = NONE` / `READ_WRITE_ROUTING_URL = NONE` |
| SS25_604 | `CREATE LOGIN` / `CREATE USER ... WITH OBJECT_ID` |
| SS25_605 | Backup `COMPRESSION (ALGORITHM = ZSTD)` (syntax unverified) |
| SS25_606 | Ordered nonclustered columnstore (`CREATE NONCLUSTERED COLUMNSTORE INDEX ... ORDER (...)`) (syntax unverified) |
| SS25_607 | Change event streaming procedures (preview; names unverified) |
| SS25_608 | Time-bound extended event sessions (syntax unverified) |
| SS25_609 | Immutable blob option on `BACKUP TO URL` (syntax unverified) |

### 700: Collations
| Code | Detects |
|---|---|
| SS25_701 | New Chinese GB18030-2022 collation names. Needs the exact names from the docs. Note the page ties these to compat level 160, so confirm whether they exist before 2025 before shipping this rule. |

### 800: Deprecated or removed (lower severity, still worth flagging)
| Code | Detects |
|---|---|
| SS25_801 | `sp_configure` of `lightweight pooling`, and Hot Add CPU usage (deprecated, not yet removed, so warn only) |
| SS25_802 | Full-text index code relying on legacy word breakers (hard to detect statically, likely skip) |

## Out of scope

Things in the release that are not T-SQL and cannot be detected from scripts: edition changes (Web, Express Advanced Services), DQS/MDS/Synapse Link/Purview discontinuation, TDS 8 and OLE DB 19 encryption defaults, PBKDF2 password hashing default, optimized locking, resource governor in Standard, and Query Store and engine performance changes. Linked server and replication setup procs (`sp_addlinkedserver`, `sp_adddistributor`) are affected by the encryption defaults, but only on the 2025 side, so there is no deployment failure on older servers.

## Build order

1. Spike: run the SQLFluff tsql dialect on one sample of each syntax and record which parse and which come back unparsable. This decides parse-based versus raw-text per rule.
2. Shared helper and test harness (SS25_1xx regex family first, as it is the simplest and clearest).
3. 200, 300, 400, 500 families.
4. 600 and 700 families, after reading the unread docs pages (list in the caveats).
5. Wire into Flyway code analysis config, and document how to enable and set severity. Built: see `FlywayRules/README.md` (wrapper package, build script and a path-loading test). Still to do: a real `flyway check -code` run against Flyway's bundled SQLFluff.

## Open questions for the owner

- Should deprecated-only items (800 family) be violations or warnings?
- Does the target include Azure SQL Database or managed instance, where some of these features arrived earlier? This plan assumes boxed SQL Server 2022 as the baseline.
