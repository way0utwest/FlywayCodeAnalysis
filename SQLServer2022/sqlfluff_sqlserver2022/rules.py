"""SS22 rule definitions: T-SQL new in SQL Server 2022 (16.x). See plan.md.

Rules report a violation for anything that fails on SQL Server 2019 (15.x) or
earlier. Classes are built with ``_make()``; SQLFluff derives the reported code
from the class name, so ``Rule_SSTWO_0101`` reports as ``SSTWO_0101`` and
``SS22_101`` is registered as an alias.
"""
import re

from sqlfluff.core.rules import BaseRule

from .helpers import (
    NewFunctionMixin,
    RawPatternMixin,
    top_level_commas,
)


def _make(num, name, base, summary, anti, best, **attrs):
    """Build a rule class. SQLFluff derives the code from the class name."""
    doc = (
        f"{summary}\n\n    **Anti-pattern**\n\n    .. code-block:: sql\n\n        {anti}\n\n"
        f"    **Best practice**\n\n    {best}\n    "
    )
    body = {"__doc__": doc, "__module__": __name__, "name": name,
            "aliases": (f"SS22_{num}",), **attrs}
    return type(f"Rule_SSTWO_0{num}", (base, BaseRule), body)


def _rx(pattern):
    return re.compile(pattern, re.IGNORECASE)


# Stays inside one statement: stop at the next CREATE/ALTER/GO/semicolon.
_ST = r"(?:(?!\bCREATE\b|\bALTER\b|\bGO\b|;)[\s\S])*?"


class _ScopedConfigOption(RawPatternMixin):
    def _what(self, match):
        return f"ALTER DATABASE SCOPED CONFIGURATION option {match.group('opt').upper()}"


class _ArgCount(NewFunctionMixin):
    """Flags a function only when called with exactly ``COMMAS + 1`` arguments."""

    COMMAS = 0

    def _accept_call(self, text, match):
        return top_level_commas(text, match.end() - 1) == self.COMMAS


_USE_NEW = "Use an alternative that exists on SQL Server 2019, or raise the target version."

RULES = [
    # ---- 100: functions, operators and query clauses -------------------------------
    _make(101, "ss22.greatest_least", NewFunctionMixin, "``GREATEST`` and ``LEAST`` are new in SQL Server 2022.",
          "SELECT GREATEST(a, b) FROM t;", "Use CASE or a VALUES/MAX subquery on SQL Server 2019.",
          FUNCTIONS=frozenset({"GREATEST", "LEAST"})),
    _make(102, "ss22.datetrunc_date_bucket", NewFunctionMixin, "``DATETRUNC`` and ``DATE_BUCKET`` are new in SQL Server 2022.",
          "SELECT DATETRUNC(month, d) FROM t;", "Use DATEADD/DATEDIFF arithmetic on SQL Server 2019.",
          FUNCTIONS=frozenset({"DATETRUNC", "DATE_BUCKET"})),
    _make(103, "ss22.generate_series", NewFunctionMixin, "``GENERATE_SERIES`` is new in SQL Server 2022 (and needs compatibility level 160).",
          "SELECT value FROM GENERATE_SERIES(1, 10);", "Use a numbers table or a recursive CTE on SQL Server 2019.",
          FUNCTIONS=frozenset({"GENERATE_SERIES"})),
    _make(104, "ss22.json_functions", NewFunctionMixin, "``JSON_OBJECT``, ``JSON_ARRAY`` and ``JSON_PATH_EXISTS`` are new in SQL Server 2022.",
          "SELECT JSON_OBJECT('a': 1);", "Use FOR JSON or string building on SQL Server 2019.",
          FUNCTIONS=frozenset({"JSON_OBJECT", "JSON_ARRAY", "JSON_PATH_EXISTS"})),
    _make(105, "ss22.isjson_type_argument", _ArgCount, "The second (type) argument of ``ISJSON`` is new in SQL Server 2022.",
          "SELECT ISJSON(x, OBJECT);", "Call ISJSON(x) and check the document shape yourself on SQL Server 2019.",
          FUNCTIONS=frozenset({"ISJSON"}), COMMAS=1, FEATURE="Use one argument."),
    _make(106, "ss22.approx_percentile", NewFunctionMixin, "``APPROX_PERCENTILE_CONT`` and ``APPROX_PERCENTILE_DISC`` are new in SQL Server 2022.",
          "SELECT APPROX_PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY x) FROM t;", "Use PERCENTILE_CONT/PERCENTILE_DISC over a window on SQL Server 2019.",
          FUNCTIONS=frozenset({"APPROX_PERCENTILE_CONT", "APPROX_PERCENTILE_DISC"})),
    _make(107, "ss22.bit_functions", NewFunctionMixin, "``LEFT_SHIFT``, ``RIGHT_SHIFT``, ``BIT_COUNT``, ``GET_BIT`` and ``SET_BIT`` are new in SQL Server 2022.",
          "SELECT BIT_COUNT(x) FROM t;", "Use & | ^ and arithmetic on SQL Server 2019.",
          FUNCTIONS=frozenset({"LEFT_SHIFT", "RIGHT_SHIFT", "BIT_COUNT", "GET_BIT", "SET_BIT"})),
    _make(108, "ss22.bit_shift_operators", RawPatternMixin, "The ``<<`` and ``>>`` bit shift operators are new in SQL Server 2022.",
          "SELECT 1 << 3;", "Multiply or divide by a power of two on SQL Server 2019.",
          PATTERN=_rx(r"(?<![<>])(?:<<|>>)(?![<>])"), WHAT="The << / >> bit shift operators"),
    _make(109, "ss22.string_split_ordinal", _ArgCount, "The third (``enable_ordinal``) argument of ``STRING_SPLIT`` is new in SQL Server 2022.",
          "SELECT value, ordinal FROM STRING_SPLIT(@s, ',', 1);", "Use two arguments and compute the position another way on SQL Server 2019.",
          FUNCTIONS=frozenset({"STRING_SPLIT"}), COMMAS=2, FEATURE="Use two arguments."),
    _make(110, "ss22.trim_characters_argument", _ArgCount, "The second (``characters``) argument of ``LTRIM`` and ``RTRIM`` is new in SQL Server 2022 (compatibility level 160).",
          "SELECT LTRIM(s, 'x');", "Use TRIM('x' FROM s) (available from SQL Server 2017) or REPLACE.",
          FUNCTIONS=frozenset({"LTRIM", "RTRIM"}), COMMAS=1, FEATURE="Use one argument."),
    _make(111, "ss22.trim_leading_trailing", RawPatternMixin, "``TRIM(LEADING | TRAILING | BOTH ...)`` is new in SQL Server 2022 (compatibility level 160).",
          "SELECT TRIM(LEADING 'x' FROM s);", "Use LTRIM/RTRIM, or plain TRIM, on SQL Server 2019.",
          PATTERN=_rx(r"(?<![\w@#$.\]])TRIM\s*\(\s*(?:LEADING|TRAILING|BOTH)\b"), WHAT="TRIM(LEADING|TRAILING|BOTH ...)"),
    _make(112, "ss22.ignore_nulls", RawPatternMixin, "``IGNORE NULLS`` / ``RESPECT NULLS`` on ``FIRST_VALUE``, ``LAST_VALUE``, ``LAG`` and ``LEAD`` are new in SQL Server 2022.",
          "SELECT LAST_VALUE(x) IGNORE NULLS OVER (ORDER BY d) FROM t;", "Use a subquery with TOP 1 ... WHERE x IS NOT NULL on SQL Server 2019.",
          PATTERN=_rx(r"\b(?:IGNORE|RESPECT)\s+NULLS\b"), WHAT="IGNORE NULLS / RESPECT NULLS"),
    _make(113, "ss22.window_clause", RawPatternMixin, "The ``WINDOW`` clause is new in SQL Server 2022 (compatibility level 160).",
          "SELECT SUM(x) OVER w FROM t WINDOW w AS (ORDER BY d);", "Repeat the OVER (...) definition on SQL Server 2019.",
          PATTERN=_rx(r"\bWINDOW\s+[A-Za-z_]\w*\s+AS\s*\("), WHAT="The WINDOW clause"),
    _make(114, "ss22.is_distinct_from", RawPatternMixin, "``IS [NOT] DISTINCT FROM`` is new in SQL Server 2022.",
          "SELECT 1 WHERE a IS NOT DISTINCT FROM b;", "Use (a = b OR (a IS NULL AND b IS NULL)) on SQL Server 2019.",
          PATTERN=_rx(r"\bIS\s+(?:NOT\s+)?DISTINCT\s+FROM\b"), WHAT="IS [NOT] DISTINCT FROM"),
    # ---- 200: DDL options and index/table features --------------------------------
    _make(201, "ss22.create_index_wait_at_low_priority", RawPatternMixin,
          "``WAIT_AT_LOW_PRIORITY`` on ``CREATE INDEX ... ONLINE = ON`` is new in SQL Server 2022.",
          "CREATE INDEX ix ON dbo.t (a) WITH (ONLINE = ON (WAIT_AT_LOW_PRIORITY (MAX_DURATION = 5 MINUTES, ABORT_AFTER_WAIT = SELF)));",
          "Omit it on SQL Server 2019 (ALTER INDEX ... REBUILD has supported it since 2014).",
          PATTERN=_rx(r"\bCREATE\s+(?:UNIQUE\s+)?(?:(?:NON)?CLUSTERED\s+)?INDEX\b" + _ST + r"\bWAIT_AT_LOW_PRIORITY\b"),
          WHAT="WAIT_AT_LOW_PRIORITY on CREATE INDEX"),
    _make(202, "ss22.statistics_auto_drop", RawPatternMixin, "The ``AUTO_DROP`` option on statistics is new in SQL Server 2022.",
          "CREATE STATISTICS s ON dbo.t (a) WITH AUTO_DROP = ON;", "Omit it on SQL Server 2019.",
          PATTERN=_rx(r"\bAUTO_DROP\s*="), WHAT="AUTO_DROP statistics option"),
    _make(203, "ss22.xml_compression", RawPatternMixin, "``XML_COMPRESSION`` is new in SQL Server 2022.",
          "CREATE TABLE dbo.t (x xml) WITH (XML_COMPRESSION = ON);", "Omit it on SQL Server 2019.",
          PATTERN=_rx(r"\bXML_COMPRESSION\s*="), WHAT="XML_COMPRESSION"),
    _make(204, "ss22.shrink_wait_at_low_priority", RawPatternMixin, "``WAIT_AT_LOW_PRIORITY`` on ``DBCC SHRINKFILE`` / ``SHRINKDATABASE`` is new in SQL Server 2022.",
          "DBCC SHRINKFILE (N'f', 100) WITH WAIT_AT_LOW_PRIORITY;", "Omit it on SQL Server 2019.",
          PATTERN=_rx(r"\bDBCC\s+SHRINK(?:FILE|DATABASE)\b" + _ST + r"\bWAIT_AT_LOW_PRIORITY\b"), WHAT="WAIT_AT_LOW_PRIORITY on DBCC SHRINK"),
    _make(205, "ss22.resumable_add_constraint", RawPatternMixin, "Resumable ``ALTER TABLE ... ADD CONSTRAINT`` (``RESUMABLE = ON``) is new in SQL Server 2022.",
          "ALTER TABLE dbo.t ADD CONSTRAINT pk PRIMARY KEY (a) WITH (ONLINE = ON, RESUMABLE = ON);",
          "Omit RESUMABLE (resumable CREATE INDEX and ALTER INDEX REBUILD exist from 2017/2019).",
          PATTERN=_rx(r"\bALTER\s+TABLE\b" + _ST + r"\bADD\s+CONSTRAINT\b" + _ST + r"\bRESUMABLE\s*=\s*ON\b"),
          WHAT="Resumable ADD CONSTRAINT"),
    _make(206, "ss22.ordered_clustered_columnstore", RawPatternMixin, "``ORDER`` on a clustered columnstore index is new in SQL Server 2022.",
          "CREATE CLUSTERED COLUMNSTORE INDEX cci ON dbo.t ORDER (a);", "Omit ORDER on SQL Server 2019.",
          PATTERN=_rx(r"\bCREATE\s+CLUSTERED\s+COLUMNSTORE\s+INDEX\b" + _ST + r"\bORDER\s*\("), WHAT="Ordered clustered columnstore index"),
    # ---- 300: database configuration, Query Store and engine features -------------
    _make(301, "ss22.compat_level_160", RawPatternMixin, "Database compatibility level 160 and above is new in SQL Server 2022 (2019 tops out at 150).",
          "ALTER DATABASE d SET COMPATIBILITY_LEVEL = 160;", "Use 150 or lower on SQL Server 2019.",
          PATTERN=_rx(r"\bCOMPATIBILITY_LEVEL\s*=\s*1[6-9]\d\b"), WHAT="COMPATIBILITY_LEVEL 160 or higher"),
    _make(302, "ss22.scoped_config_options", _ScopedConfigOption, "Database scoped configuration options added in SQL Server 2022.",
          "ALTER DATABASE SCOPED CONFIGURATION SET DOP_FEEDBACK = ON;", "Leave these options out on SQL Server 2019.",
          PATTERN=_rx(r"\bALTER\s+DATABASE\s+SCOPED\s+CONFIGURATION\s+(?:FOR\s+SECONDARY\s+)?SET\s+(?P<opt>"
                      r"ASYNC_STATS_UPDATE_WAIT_AT_LOW_PRIORITY|CE_FEEDBACK|DOP_FEEDBACK|EXEC_QUERY_STATS_FOR_SCALAR_FUNCTIONS"
                      r"|FORCE_SHOWPLAN_RUNTIME_PARAMETER_COLLECTION|LEDGER_DIGEST_STORAGE_ENDPOINT"
                      r"|MEMORY_GRANT_FEEDBACK_PERCENTILE_GRANT|MEMORY_GRANT_FEEDBACK_PERSISTENCE|OPTIMIZED_PLAN_FORCING"
                      r"|PARAMETER_SENSITIVE_PLAN_OPTIMIZATION|PAUSED_RESUMABLE_INDEX_ABORT_DURATION_MINUTES)\b"),
          FEATURE="These options are Applies-to SQL Server 2022 (16.x) in the docs."),
    _make(303, "ss22.query_store_hints", RawPatternMixin, "Query Store hints and the new Query Store views are new in SQL Server 2022.",
          "EXEC sys.sp_query_store_set_hints @query_id = 1, @query_hints = N'OPTION (MAXDOP 1)';",
          "Use a plan guide on SQL Server 2019.",
          KEEP_STRINGS=True,
          PATTERN=_rx(r"\bsp_query_store_(?:set|clear)_hints\b|\bquery_store_(?:query_hints|plan_feedback|query_variant)\b"
                      r"|\bDISABLE_OPTIMIZED_PLAN_FORCING\b"),
          WHAT="Query Store hints / plan feedback / query variant"),
    _make(304, "ss22.query_store_secondary", RawPatternMixin, "Query Store on readable secondary replicas (``ALTER DATABASE ... FOR SECONDARY SET``) is new in SQL Server 2022.",
          "ALTER DATABASE d FOR SECONDARY SET QUERY_STORE = ON;", "Omit it on SQL Server 2019.",
          PATTERN=_rx(r"\bALTER\s+DATABASE\s+(?!SCOPED\b)\S+\s+FOR\s+SECONDARY\b"), WHAT="ALTER DATABASE ... FOR SECONDARY SET"),
    _make(305, "ss22.ledger", RawPatternMixin, "Ledger tables and databases are new in SQL Server 2022.",
          "CREATE TABLE dbo.t (a int) WITH (LEDGER = ON);", "Use temporal tables and auditing on SQL Server 2019.",
          PATTERN=_rx(r"\bLEDGER\s*=\s*ON\b|\bLEDGER_VIEW\s*=|\bAPPEND_ONLY\s*=\s*ON\b"
                      r"|\bGENERATED\s+ALWAYS\s+AS\s+(?:TRANSACTION_ID|SEQUENCE_NUMBER)\b"
                      r"|\bsp_(?:generate|verify)_database_ledger\w*\b|\bsys\.database_ledger_\w+|\bsys\.ledger_(?:table|column)_history\b"),
          WHAT="Ledger"),
    _make(306, "ss22.contained_availability_group", RawPatternMixin, "Contained availability groups are new in SQL Server 2022.",
          "CREATE AVAILABILITY GROUP ag WITH (CONTAINED) FOR REPLICA ON N'a' WITH (ENDPOINT_URL = N'TCP://a:5022');",
          "Create a regular availability group on SQL Server 2019.",
          PATTERN=_rx(r"\bCREATE\s+AVAILABILITY\s+GROUP\b" + _ST + r"\bCONTAINED\b"), WHAT="CONTAINED availability group"),
    _make(307, "ss22.snapshot_backup", RawPatternMixin, "T-SQL snapshot backup (``SUSPEND_FOR_SNAPSHOT_BACKUP``, ``METADATA_ONLY``, ``BACKUP GROUP/SERVER``) is new in SQL Server 2022.",
          "ALTER DATABASE d SET SUSPEND_FOR_SNAPSHOT_BACKUP = ON;", "Use a VDI/VSS snapshot client on SQL Server 2019.",
          PATTERN=_rx(r"\bSUSPEND_FOR_SNAPSHOT_BACKUP\b|\bMETADATA_ONLY\b|\bBACKUP\s+(?:GROUP|SERVER)\b|\bdm_server_suspend_status\b"),
          WHAT="T-SQL snapshot backup"),
    _make(308, "ss22.change_feed", RawPatternMixin, "Change feed (Azure Synapse Link) procedures and views are new in SQL Server 2022.",
          "EXEC sys.sp_change_feed_enable_db;", "Avoid on SQL Server 2019.",
          PATTERN=_rx(r"\b(?:sp|dm)_(?:help_)?change_feed\w*"), WHAT="Change feed (Synapse Link)"),
    # ---- 400: security -------------------------------------------------------------
    _make(401, "ss22.new_server_roles", RawPatternMixin, "The ``##MS_...##`` fixed server roles are new in SQL Server 2022.",
          "ALTER SERVER ROLE [##MS_ServerStateReader##] ADD MEMBER [app];", "Grant the underlying permission to a user-defined server role on SQL Server 2019.",
          KEEP_STRINGS=True, KEEP_QUOTED=True,
          PATTERN=_rx(r"##MS_(?:DatabaseConnector|LoginManager|DatabaseManager|ServerStateManager|ServerStateReader"
                      r"|ServerPerformanceStateReader|ServerSecurityStateReader|DefinitionReader"
                      r"|PerformanceDefinitionReader|SecurityDefinitionReader)##"),
          WHAT="A SQL Server 2022 fixed server role"),
    _make(402, "ss22.new_permissions", RawPatternMixin, "The granular ``VIEW ... PERFORMANCE/SECURITY STATE`` and ``... DEFINITION`` permissions are new in SQL Server 2022.",
          "GRANT VIEW SERVER PERFORMANCE STATE TO [app];", "Grant VIEW SERVER STATE / VIEW DEFINITION on SQL Server 2019.",
          PATTERN=_rx(r"\bVIEW\s+(?:SERVER|DATABASE)\s+(?:PERFORMANCE|SECURITY)\s+STATE\b"
                      r"|\bVIEW\s+(?:ANY\s+)?(?:PERFORMANCE|SECURITY)\s+DEFINITION\b"
                      r"|\bVIEW\s+ANY\s+CRYPTOGRAPHICALLY\s+SECURED\s+DEFINITION\b"),
          WHAT="A SQL Server 2022 granular permission"),
    _make(403, "ss22.granular_unmask", RawPatternMixin, "Schema-, table- and column-level ``UNMASK`` are new in SQL Server 2022.",
          "GRANT UNMASK ON SCHEMA::dbo TO [app];", "Grant UNMASK at database level on SQL Server 2019.",
          PATTERN=_rx(r"\b(?:GRANT|DENY|REVOKE)\s+UNMASK\s+ON\b"), WHAT="Granular UNMASK"),
    _make(404, "ss22.datetime_mask", RawPatternMixin, "The ``datetime()`` dynamic data masking function is new in SQL Server 2022.",
          "ALTER TABLE dbo.t ALTER COLUMN d ADD MASKED WITH (FUNCTION = 'datetime(\"Y\")');", "Use default() or a custom view on SQL Server 2019.",
          KEEP_STRINGS=True, PATTERN=_rx(r"\bFUNCTION\s*=\s*N?'\s*datetime\s*\("), WHAT="datetime() masking function"),
    _make(405, "ss22.entra_external_provider", RawPatternMixin, "``CREATE LOGIN`` / ``CREATE USER ... FROM EXTERNAL PROVIDER`` (Microsoft Entra) is new in SQL Server 2022.",
          "CREATE LOGIN [a@b.com] FROM EXTERNAL PROVIDER;", "Use Windows or SQL authentication on SQL Server 2019. Boxed SQL Server needs an Arc-enabled 2022 instance.",
          PATTERN=_rx(r"\bCREATE\s+(?:LOGIN|USER)\b" + _ST + r"\bFROM\s+EXTERNAL\s+PROVIDER\b"), WHAT="FROM EXTERNAL PROVIDER (Microsoft Entra)"),
    _make(406, "ss22.pfx_format", RawPatternMixin, "``FORMAT = 'PFX'`` on certificates is new in SQL Server 2022.",
          "CREATE CERTIFICATE c FROM FILE = 'c.pfx' WITH FORMAT = 'PFX', PRIVATE KEY (DECRYPTION BY PASSWORD = 'x');",
          "Use CER and PVK files on SQL Server 2019.",
          KEEP_STRINGS=True, PATTERN=_rx(r"\bFORMAT\s*=\s*N?'PFX'"), WHAT="FORMAT = 'PFX'"),
    _make(407, "ss22.symmetric_key_backup", RawPatternMixin, "``BACKUP SYMMETRIC KEY`` and ``RESTORE SYMMETRIC KEY`` are new in SQL Server 2022.",
          "BACKUP SYMMETRIC KEY k TO FILE = 'k.key' ENCRYPTION BY PASSWORD = 'x';", "Recreate the key from its source material on SQL Server 2019.",
          PATTERN=_rx(r"\b(?:BACKUP|RESTORE)\s+SYMMETRIC\s+KEY\b"), WHAT="BACKUP/RESTORE SYMMETRIC KEY"),
    _make(408, "ss22.master_key_url", RawPatternMixin, "``BACKUP/RESTORE MASTER KEY`` to or from a ``URL`` is new in SQL Server 2022.",
          "BACKUP MASTER KEY TO URL = 'https://a.blob.core.windows.net/c/mk' ENCRYPTION BY PASSWORD = 'x';", "Back up to FILE on SQL Server 2019.",
          PATTERN=_rx(r"\bBACKUP\s+MASTER\s+KEY\s+TO\s+URL\b|\bRESTORE\s+MASTER\s+KEY\s+FROM\s+URL\b"), WHAT="MASTER KEY TO/FROM URL"),
    # ---- 500: backup, storage and data virtualization ------------------------------
    _make(501, "ss22.s3_object_storage", RawPatternMixin, "S3-compatible, ``abs://`` and ``adls://`` storage locations are new in SQL Server 2022.",
          "BACKUP DATABASE d TO URL = 's3://host:9000/bucket/d.bak';", "Use Azure blob URLs (https://) or disk on SQL Server 2019.",
          KEEP_STRINGS=True, PATTERN=_rx(r"'\s*(?:s3|abs|adls)://|\bIDENTITY\s*=\s*N?'S3\s+Access\s+Key'"), WHAT="S3 / abs / adls storage"),
    _make(502, "ss22.external_format_delta", RawPatternMixin, "``FORMAT_TYPE = DELTA`` on an external file format is new in SQL Server 2022.",
          "CREATE EXTERNAL FILE FORMAT ff WITH (FORMAT_TYPE = DELTA);", "Avoid on SQL Server 2019.",
          PATTERN=_rx(r"\bFORMAT_TYPE\s*=\s*DELTA\b"), WHAT="FORMAT_TYPE = DELTA"),
    _make(503, "ss22.backup_compression_algorithm", RawPatternMixin, "The backup ``COMPRESSION (ALGORITHM = ...)`` clause and hardware offload (QAT) are new in SQL Server 2022.",
          "BACKUP DATABASE d TO DISK = 'x.bak' WITH COMPRESSION (ALGORITHM = MS_XPRESS);", "Use plain WITH COMPRESSION on SQL Server 2019.",
          KEEP_STRINGS=True,
          PATTERN=_rx(r"\bALGORITHM\s*=\s*(?:MS_XPRESS|QAT_DEFLATE|ZSTD)\b|\bHARDWARE_OFFLOAD\b"
                      r"|\bsp_configure\s+N?'(?:backup\s+compression\s+algorithm|hardware\s+offload\s+\w+)'|\bdm_server_accelerator_status\b"),
          WHAT="Backup compression algorithm / hardware offload"),
]


# SQLFluff builds the rule code from the class name, and the plugin part of the name
# cannot contain digits. Override the reported code so violations read SS2022_nnn.
# (The SS22_nnn aliases still work.)
for _rule in RULES:
    _rule.code = "SS2022_" + _rule.code.split("_")[1].lstrip("0")
