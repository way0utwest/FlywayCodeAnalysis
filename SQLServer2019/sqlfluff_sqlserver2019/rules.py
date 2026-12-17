"""SS19 rule definitions: T-SQL new in SQL Server 2019 (15.x). See plan.md.

Rules report a violation for anything that fails on SQL Server 2017 (14.x) or
earlier. Classes are built with ``_make()``. SQLFluff derives a rule's code from
its class name (``Rule_SSNINE_0101``), and the plugin part cannot contain digits, so
the ``code`` is overridden at the bottom of this file to ``SS2019_101``.
``SS19_101`` is kept as an alias.
"""
import re

from sqlfluff.core.rules import BaseRule

from .helpers import NewFunctionMixin, RawPatternMixin


def _make(num, name, base, summary, anti, best, **attrs):
    """Build a rule class. SQLFluff derives the code from the class name."""
    doc = (
        f"{summary}\n\n    **Anti-pattern**\n\n    .. code-block:: sql\n\n        {anti}\n\n"
        f"    **Best practice**\n\n    {best}\n    "
    )
    body = {"__doc__": doc, "__module__": __name__, "name": name,
            "aliases": (f"SS19_{num}",), **attrs}
    return type(f"Rule_SSNINE_0{num}", (base, BaseRule), body)


def _rx(pattern):
    return re.compile(pattern, re.IGNORECASE)


# Stays inside one statement: stop at the next CREATE/ALTER/GO/semicolon.
_ST = r"(?:(?!\bCREATE\b|\bALTER\b|\bGO\b|;)[\s\S])*?"


class _ScopedConfigOption(RawPatternMixin):
    def _what(self, match):
        return f"ALTER DATABASE SCOPED CONFIGURATION option {match.group('opt').upper()}"


RULES = [
    # ---- 100: functions, graph and query syntax --------------------------------------
    _make(101, "ss19.approx_count_distinct", NewFunctionMixin, "``APPROX_COUNT_DISTINCT`` is new in SQL Server 2019.",
          "SELECT APPROX_COUNT_DISTINCT(a) FROM t;", "Use COUNT(DISTINCT a) on SQL Server 2017.",
          FUNCTIONS=frozenset({"APPROX_COUNT_DISTINCT"})),
    _make(102, "ss19.graph_arbitrary_length_path", RawPatternMixin, "SQL Graph arbitrary-length paths (``SHORTEST_PATH``) are new in SQL Server 2019.",
          "SELECT a.name FROM Person a, friend FOR PATH f WHERE MATCH(SHORTEST_PATH(a(-(f)->a)+));",
          "Use fixed-length MATCH patterns on SQL Server 2017.",
          PATTERN=_rx(r"\bSHORTEST_PATH\s*\(|\bLAST_NODE\s*\(|\bFOR\s+PATH\b|\bGRAPH\s+PATH\b"),
          WHAT="SQL Graph SHORTEST_PATH / LAST_NODE / FOR PATH / GRAPH PATH",
          FEATURE="The MATCH page says SHORTEST_PATH was introduced in SQL Server 2019; LAST_NODE, FOR PATH and GRAPH PATH are part of the same syntax."),
    _make(103, "ss19.graph_edge_constraint", RawPatternMixin, "Edge constraints (``CONNECTION (a TO b)``) on graph edge tables are new in SQL Server 2019.",
          "CREATE TABLE bought (n int, CONSTRAINT ec CONNECTION (Customer TO Product)) AS EDGE;",
          "Leave edge constraints out on SQL Server 2017.",
          PATTERN=_rx(r"\bCONNECTION\s*\([^()]*?\bTO\b[^()]*\)"),
          WHAT="Graph edge constraint (CONNECTION ... TO ...)"),
    # ---- 200: index, table and recovery options ----------------------------------------
    _make(201, "ss19.optimize_for_sequential_key", RawPatternMixin, "The ``OPTIMIZE_FOR_SEQUENTIAL_KEY`` index option is new in SQL Server 2019.",
          "CREATE INDEX ix ON dbo.t (a) WITH (OPTIMIZE_FOR_SEQUENTIAL_KEY = ON);", "Leave the option out on SQL Server 2017.",
          PATTERN=_rx(r"\bOPTIMIZE_FOR_SEQUENTIAL_KEY\b"), WHAT="OPTIMIZE_FOR_SEQUENTIAL_KEY"),
    _make(202, "ss19.resumable_create_index", RawPatternMixin, "``RESUMABLE = ON`` on ``CREATE INDEX`` is new in SQL Server 2019 (resumable ``ALTER INDEX ... REBUILD`` exists in 2017).",
          "CREATE INDEX ix ON dbo.t (a) WITH (ONLINE = ON, RESUMABLE = ON);", "Use a normal (non-resumable) CREATE INDEX on SQL Server 2017.",
          PATTERN=_rx(r"\bCREATE\s+(?:UNIQUE\s+)?(?:CLUSTERED\s+|NONCLUSTERED\s+)?INDEX\b" + _ST + r"\bRESUMABLE\s*=\s*ON\b"),
          WHAT="Resumable CREATE INDEX"),
    _make(203, "ss19.online_clustered_columnstore", RawPatternMixin, "``ONLINE = ON`` on ``CREATE CLUSTERED COLUMNSTORE INDEX`` is new in SQL Server 2019.",
          "CREATE CLUSTERED COLUMNSTORE INDEX cci ON dbo.t WITH (ONLINE = ON);", "Build the clustered columnstore index offline on SQL Server 2017.",
          PATTERN=_rx(r"\bCREATE\s+CLUSTERED\s+COLUMNSTORE\s+INDEX\b" + _ST + r"\bONLINE\s*=\s*ON\b"),
          WHAT="Online clustered columnstore index build",
          FEATURE="Online REBUILD of a clustered columnstore index (ALTER INDEX) is also 2019 but cannot be detected without index types."),
    _make(204, "ss19.accelerated_database_recovery", RawPatternMixin, "Accelerated database recovery (ADR) is new in SQL Server 2019.",
          "ALTER DATABASE d SET ACCELERATED_DATABASE_RECOVERY = ON;", "Leave ADR out on SQL Server 2017.",
          PATTERN=_rx(r"\bACCELERATED_DATABASE_RECOVERY\b|\bPERSISTENT_VERSION_STORE_FILEGROUP\b"
                      r"|\bdm_tran_(?:persistent_version_store_stats|aborted_transactions)\b"),
          WHAT="Accelerated database recovery"),
    # ---- 300: database settings, performance and monitoring --------------------------------
    _make(301, "ss19.compatibility_level_150", RawPatternMixin, "Database compatibility level 150 is new in SQL Server 2019.",
          "ALTER DATABASE d SET COMPATIBILITY_LEVEL = 150;", "Use level 140 or lower on SQL Server 2017.",
          PATTERN=_rx(r"\bCOMPATIBILITY_LEVEL\s*=\s*150\b"), WHAT="COMPATIBILITY_LEVEL = 150"),
    _make(302, "ss19.scoped_configuration_options", _ScopedConfigOption, "These ``ALTER DATABASE SCOPED CONFIGURATION`` options are new in SQL Server 2019.",
          "ALTER DATABASE SCOPED CONFIGURATION SET LAST_QUERY_PLAN_STATS = ON;", "Leave these options out on SQL Server 2017.",
          PATTERN=_rx(r"\bALTER\s+DATABASE\s+SCOPED\s+CONFIGURATION\s+(?:FOR\s+SECONDARY\s+)?SET\s+(?P<opt>"
                      r"ACCELERATED_PLAN_FORCING|BATCH_MODE_ADAPTIVE_JOINS|BATCH_MODE_MEMORY_GRANT_FEEDBACK"
                      r"|BATCH_MODE_ON_ROWSTORE|DEFERRED_COMPILATION_TV|ELEVATE_ONLINE|ELEVATE_RESUMABLE"
                      r"|INTERLEAVED_EXECUTION_TVF|ISOLATE_SECURITY_POLICY_CARDINALITY|GLOBAL_TEMPORARY_TABLE_AUTO_DROP"
                      r"|LAST_QUERY_PLAN_STATS|LIGHTWEIGHT_QUERY_PROFILING|OPTIMIZE_FOR_AD_HOC_WORKLOADS"
                      r"|ROW_MODE_MEMORY_GRANT_FEEDBACK|TSQL_SCALAR_UDF_INLINING|VERBOSE_TRUNCATION_WARNINGS)\b"),
          FEATURE="These options are Applies-to SQL Server 2019 (15.x) in the docs."),
    _make(303, "ss19.clear_procedure_cache_handle", RawPatternMixin, "Clearing one plan with ``ALTER DATABASE SCOPED CONFIGURATION CLEAR PROCEDURE_CACHE <plan_handle>`` is new in SQL Server 2019.",
          "ALTER DATABASE SCOPED CONFIGURATION CLEAR PROCEDURE_CACHE 0x06000100;", "Use DBCC FREEPROCCACHE (plan_handle) on SQL Server 2017.",
          PATTERN=_rx(r"\bCLEAR\s+PROCEDURE_CACHE\s+0x[0-9a-f]+"), WHAT="CLEAR PROCEDURE_CACHE with a plan handle"),
    _make(304, "ss19.query_store_custom_capture", RawPatternMixin, "Query Store ``QUERY_CAPTURE_MODE = CUSTOM`` and ``QUERY_CAPTURE_POLICY`` are new in SQL Server 2019.",
          "ALTER DATABASE d SET QUERY_STORE = ON (QUERY_CAPTURE_MODE = CUSTOM);", "Use QUERY_CAPTURE_MODE = AUTO or ALL on SQL Server 2017.",
          PATTERN=_rx(r"\bQUERY_CAPTURE_MODE\s*=\s*CUSTOM\b|\bQUERY_CAPTURE_POLICY\b"), WHAT="Query Store custom capture policy"),
    _make(305, "ss19.plan_stats_page_info", RawPatternMixin, "``sys.dm_exec_query_plan_stats``, ``sys.dm_db_page_info`` and ``sys.fn_PageResCracker`` are new in SQL Server 2019.",
          "SELECT * FROM sys.dm_db_page_info(1, 1, 1, 'DETAILED');", "Use DBCC PAGE or other diagnostics on SQL Server 2017.",
          PATTERN=_rx(r"\b(?:dm_exec_query_plan_stats|dm_db_page_info|fn_PageResCracker)\b"), WHAT="2019 diagnostic DMF"),
    _make(306, "ss19.scalar_udf_inline_option", RawPatternMixin, "The ``INLINE = ON | OFF`` function option (scalar UDF inlining) is new in SQL Server 2019.",
          "CREATE FUNCTION dbo.f(@a int) RETURNS int WITH INLINE = ON AS BEGIN RETURN @a; END;", "Leave INLINE out on SQL Server 2017.",
          PATTERN=_rx(r"\b(?:CREATE|ALTER)\s+(?:OR\s+ALTER\s+)?FUNCTION\b" + _ST + r"\bINLINE\s*=\s*(?:ON|OFF)\b"),
          WHAT="Function option INLINE"),
    _make(307, "ss19.new_use_hints", RawPatternMixin, "The ``DISABLE_DEFERRED_COMPILATION_TV``, ``DISABLE_ROW_MODE_MEMORY_GRANT_FEEDBACK`` and ``DISABLE_TSQL_SCALAR_UDF_INLINING`` query hints are new in SQL Server 2019.",
          "SELECT a FROM t OPTION (USE HINT ('DISABLE_TSQL_SCALAR_UDF_INLINING'));", "Leave these hints out on SQL Server 2017.",
          KEEP_STRINGS=True,
          PATTERN=_rx(r"\bDISABLE_(?:DEFERRED_COMPILATION_TV|ROW_MODE_MEMORY_GRANT_FEEDBACK|TSQL_SCALAR_UDF_INLINING)\b"),
          WHAT="2019 USE HINT name",
          FEATURE="Each hint belongs to a feature introduced in 2019."),
    _make(308, "ss19.fractional_memory_grant_percent", RawPatternMixin, "A fractional ``REQUEST_MAX_MEMORY_GRANT_PERCENT`` on a workload group is new in SQL Server 2019 (it was an integer before).",
          "CREATE WORKLOAD GROUP g WITH (REQUEST_MAX_MEMORY_GRANT_PERCENT = 2.5);", "Use a whole number on SQL Server 2017.",
          PATTERN=_rx(r"\bREQUEST_MAX_MEMORY_GRANT_PERCENT\s*=\s*\d+\.\d+"), WHAT="Fractional REQUEST_MAX_MEMORY_GRANT_PERCENT"),
    _make(309, "ss19.memory_optimized_server_config", RawPatternMixin, "``ALTER SERVER CONFIGURATION SET MEMORY_OPTIMIZED`` (memory-optimized tempdb metadata, hybrid buffer pool) is new in SQL Server 2019.",
          "ALTER SERVER CONFIGURATION SET MEMORY_OPTIMIZED TEMPDB_METADATA = ON;", "Leave these server settings out on SQL Server 2017.",
          PATTERN=_rx(r"\bALTER\s+SERVER\s+CONFIGURATION\s+SET\s+MEMORY_OPTIMIZED\b"), WHAT="ALTER SERVER CONFIGURATION SET MEMORY_OPTIMIZED"),
    # ---- 400: security and collations --------------------------------------------------------
    _make(401, "ss19.sensitivity_classification", RawPatternMixin, "Data classification (``ADD / DROP SENSITIVITY CLASSIFICATION``) is new in SQL Server 2019.",
          "ADD SENSITIVITY CLASSIFICATION TO dbo.t.a WITH (LABEL = 'Confidential');", "Track classifications outside the database on SQL Server 2017.",
          PATTERN=_rx(r"\b(?:ADD|DROP)\s+SENSITIVITY\s+CLASSIFICATION\b|\bsensitivity_classifications\b"),
          WHAT="Sensitivity classification",
          FEATURE="The sys.sensitivity_classifications page gives no version number; it is flagged because the ADD/DROP statements are 2019."),
    _make(402, "ss19.utf8_collation", RawPatternMixin, "UTF-8 collations (names ending ``_UTF8``) are new in SQL Server 2019.",
          "CREATE TABLE dbo.t (a varchar(10) COLLATE Latin1_General_100_CI_AS_SC_UTF8);", "Use a non-UTF8 collation on SQL Server 2017.",
          PATTERN=_rx(r"\bCOLLATE\s+\w*_UTF8\b"), WHAT="UTF-8 collation",
          FEATURE="Bracketed collation names are blanked, so they are not checked."),
    # ---- 500: availability groups, extensibility and PolyBase ----------------------------------
    _make(501, "ss19.ag_read_write_routing_url", RawPatternMixin, "``READ_WRITE_ROUTING_URL`` (secondary-to-primary connection redirection) is new in SQL Server 2019.",
          "CREATE AVAILABILITY GROUP ag WITH (CLUSTER_TYPE = NONE) FOR REPLICA ON N'a' WITH (PRIMARY_ROLE (READ_WRITE_ROUTING_URL = 'TCP://a:1433'));",
          "Leave connection redirection out on SQL Server 2017.",
          PATTERN=_rx(r"\bREAD_WRITE_ROUTING_URL\b"), WHAT="READ_WRITE_ROUTING_URL",
          FEATURE="The SQL Server 2025 pack also flags READ_WRITE_ROUTING_URL = NONE."),
    _make(502, "ss19.external_language", RawPatternMixin, "``EXTERNAL LANGUAGE`` objects (``CREATE / ALTER / DROP EXTERNAL LANGUAGE``) are new in SQL Server 2019.",
          "CREATE EXTERNAL LANGUAGE Java FROM (CONTENT = N'x.zip', FILE_NAME = 'javaextension.dll');", "Use R or Python only on SQL Server 2017.",
          PATTERN=_rx(r"\bEXTERNAL\s+LANGUAGE\b|\bexternal_languages\b|\bexternal_language_files\b"), WHAT="External language"),
    _make(503, "ss19.custom_external_script_language", RawPatternMixin, "Languages other than R and Python in ``sp_execute_external_script`` and ``CREATE EXTERNAL LIBRARY`` (and the ``PLATFORM`` clause) are new in SQL Server 2019.",
          "EXEC sp_execute_external_script @language = N'Java', @script = N'x';", "Use R or Python on SQL Server 2017.",
          KEEP_STRINGS=True,
          PATTERN=_rx(r"@language\s*=\s*N?'(?!(?:R|Python)')[A-Za-z]\w*'"
                      r"|\bCREATE\s+EXTERNAL\s+LIBRARY\b" + _ST + r"(?:\bLANGUAGE\s*=\s*N?'(?!(?:R|Python)')[A-Za-z]\w*'|\bPLATFORM\s*=)"),
          WHAT="Custom language in external script / library"),
    _make(504, "ss19.polybase_external_sources", RawPatternMixin, "PolyBase sources ``sqlserver://``, ``oracle://``, ``teradata://``, ``mongodb://``, ``odbc://`` and the ``CONNECTION_OPTIONS`` and ``PUSHDOWN`` options are new in SQL Server 2019.",
          "CREATE EXTERNAL DATA SOURCE s WITH (LOCATION = 'oracle://10.0.0.1:1521', PUSHDOWN = ON);", "Use only hdfs://, wasbs:// and https:// sources on SQL Server 2017.",
          KEEP_STRINGS=True,
          PATTERN=_rx(r"\bLOCATION\s*=\s*N?'(?:sqlserver|oracle|teradata|mongodb|odbc)://|\bCONNECTION_OPTIONS\s*=|\bPUSHDOWN\s*=\s*(?:ON|OFF)\b"),
          WHAT="2019 PolyBase external data source"),
]


# SQLFluff builds the rule code from the class name, and the plugin part of the name
# cannot contain digits. Override the reported code so violations read SS2019_nnn.
# (The SS19_nnn aliases still work.)
for _rule in RULES:
    _rule.code = "SS2019_" + _rule.code.split("_")[1].lstrip("0")
