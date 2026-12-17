"""SS25 rule definitions. See plan.md for the catalogue.

Class names are ``Rule_SSNEW_0101`` (SQLFluff derives the code from the name and the
plugin part cannot contain digits); the ``code`` is overridden at the bottom of this
file to ``SS2025_101``. ``SS25_101`` is kept as an alias.
"""
from sqlfluff.core.rules import BaseRule

import re

from .helpers import (
    NewDataTypeMixin,
    NewFunctionMixin,
    RawPatternMixin,
    top_level_commas,
)

_REGEX = (
    "Regular expression functions are not available in SQL Server 2022 or earlier."
)




class Rule_SSNEW_0101(NewFunctionMixin, BaseRule):
    """``REGEXP_LIKE`` is new in SQL Server 2025.

    **Anti-pattern**

    .. code-block:: sql

        SELECT 1 WHERE REGEXP_LIKE(name, '^a');

    **Best practice**

    Use ``LIKE``/``PATINDEX`` when deploying to SQL Server 2022 or earlier.
    """

    aliases = ("SS25_101",)
    name = "ss25.regexp_like"
    FUNCTIONS = frozenset({"REGEXP_LIKE"})
    FEATURE = _REGEX


class Rule_SSNEW_0102(NewFunctionMixin, BaseRule):
    """``REGEXP_REPLACE`` is new in SQL Server 2025.

    **Anti-pattern**

    .. code-block:: sql

        SELECT REGEXP_REPLACE(name, 'a', 'b') FROM t;

    **Best practice**

    Use ``REPLACE``/``STUFF`` when deploying to SQL Server 2022 or earlier.
    """

    aliases = ("SS25_102",)
    name = "ss25.regexp_replace"
    FUNCTIONS = frozenset({"REGEXP_REPLACE"})
    FEATURE = _REGEX


class Rule_SSNEW_0103(NewFunctionMixin, BaseRule):
    """``REGEXP_SUBSTR`` is new in SQL Server 2025.

    **Anti-pattern**

    .. code-block:: sql

        SELECT REGEXP_SUBSTR(name, '[0-9]+') FROM t;

    **Best practice**

    Use ``SUBSTRING``/``PATINDEX`` when deploying to SQL Server 2022 or earlier.
    """

    aliases = ("SS25_103",)
    name = "ss25.regexp_substr"
    FUNCTIONS = frozenset({"REGEXP_SUBSTR"})
    FEATURE = _REGEX


class Rule_SSNEW_0104(NewFunctionMixin, BaseRule):
    """``REGEXP_INSTR`` is new in SQL Server 2025.

    **Anti-pattern**

    .. code-block:: sql

        SELECT REGEXP_INSTR(name, '[0-9]') FROM t;

    **Best practice**

    Use ``PATINDEX``/``CHARINDEX`` when deploying to SQL Server 2022 or earlier.
    """

    aliases = ("SS25_104",)
    name = "ss25.regexp_instr"
    FUNCTIONS = frozenset({"REGEXP_INSTR"})
    FEATURE = _REGEX


class Rule_SSNEW_0105(NewFunctionMixin, BaseRule):
    """``REGEXP_COUNT`` is new in SQL Server 2025.

    **Anti-pattern**

    .. code-block:: sql

        SELECT REGEXP_COUNT(name, 'a') FROM t;

    **Best practice**

    Use ``LEN``/``REPLACE`` arithmetic when deploying to SQL Server 2022 or earlier.
    """

    aliases = ("SS25_105",)
    name = "ss25.regexp_count"
    FUNCTIONS = frozenset({"REGEXP_COUNT"})
    FEATURE = _REGEX


class Rule_SSNEW_0106(NewFunctionMixin, BaseRule):
    """``REGEXP_MATCHES`` (table-valued) is new in SQL Server 2025.

    **Anti-pattern**

    .. code-block:: sql

        SELECT * FROM REGEXP_MATCHES('abc', 'b');

    **Best practice**

    Avoid when deploying to SQL Server 2022 or earlier.
    """

    aliases = ("SS25_106",)
    name = "ss25.regexp_matches"
    FUNCTIONS = frozenset({"REGEXP_MATCHES"})
    FEATURE = _REGEX


class Rule_SSNEW_0107(NewFunctionMixin, BaseRule):
    """``REGEXP_SPLIT_TO_TABLE`` (table-valued) is new in SQL Server 2025.

    **Anti-pattern**

    .. code-block:: sql

        SELECT * FROM REGEXP_SPLIT_TO_TABLE('a,b', ',');

    **Best practice**

    Use ``STRING_SPLIT`` when deploying to SQL Server 2022 or earlier.
    """

    aliases = ("SS25_107",)
    name = "ss25.regexp_split_to_table"
    FUNCTIONS = frozenset({"REGEXP_SPLIT_TO_TABLE"})
    FEATURE = _REGEX



def _make(num, name, base, summary, anti, best, **attrs):
    """Build a rule class. SQLFluff derives the code from the class name."""
    doc = (
        f"{summary}\n\n    **Anti-pattern**\n\n    .. code-block:: sql\n\n        {anti}\n\n"
        f"    **Best practice**\n\n    {best}\n    "
    )
    body = {"__doc__": doc, "__module__": __name__, "name": name,
            "aliases": (f"SS25_{num}",), **attrs}
    return type(f"Rule_SSNEW_0{num}", (base, BaseRule), body)


def _rx(pattern):
    return re.compile(pattern, re.IGNORECASE)


class _ScopedConfigOption(RawPatternMixin):
    def _what(self, match):
        return f"ALTER DATABASE SCOPED CONFIGURATION option {match.group('opt').upper()}"


class _SubstringTwoArgs(NewFunctionMixin):
    def _accept_call(self, text, match):
        # SUBSTRING(expr, start): length omitted, so exactly one top-level comma.
        return top_level_commas(text, match.end() - 1) == 1


NEW_RULES = [
    # 200: JSON
    _make(201, "ss25.json_type", NewDataTypeMixin, "The ``json`` data type is new in SQL Server 2025.",
          "CREATE TABLE dbo.t (doc json);", "Use nvarchar(max) with ISJSON() on SQL Server 2022 or earlier.",
          TYPES=frozenset({"JSON"}), FEATURE="Use nvarchar(max) with an ISJSON() check on older versions."),
    _make(202, "ss25.create_json_index", RawPatternMixin, "``CREATE JSON INDEX`` is new in SQL Server 2025.",
          "CREATE JSON INDEX ix ON dbo.t (doc);", "Use computed columns plus normal indexes on older versions.",
          PATTERN=_rx(r"\bCREATE\s+JSON\s+INDEX\b"), WHAT="CREATE JSON INDEX"),
    _make(203, "ss25.json_aggregates", NewFunctionMixin, "``JSON_OBJECTAGG`` and ``JSON_ARRAYAGG`` are new in SQL Server 2025.",
          "SELECT JSON_ARRAYAGG(v) FROM t;", "Use FOR JSON on older versions.",
          FUNCTIONS=frozenset({"JSON_OBJECTAGG", "JSON_ARRAYAGG"}), FEATURE="Use FOR JSON on older versions."),
    # 300: vectors and AI
    _make(301, "ss25.vector_type", NewDataTypeMixin, "The ``VECTOR`` data type is new in SQL Server 2025.",
          "CREATE TABLE dbo.t (v VECTOR(3));", "Store embeddings as varbinary or JSON text on older versions.",
          TYPES=frozenset({"VECTOR"})),
    _make(302, "ss25.vector_functions", NewFunctionMixin, "``VECTOR_*`` functions are new in SQL Server 2025.",
          "SELECT VECTOR_DISTANCE('cosine', a, b) FROM t;", "Avoid on SQL Server 2022 or earlier.",
          FUNCTIONS=frozenset({"VECTOR_DISTANCE", "VECTOR_NORM", "VECTOR_NORMALIZE", "VECTORPROPERTY"})),
    _make(308, "ss25.vector_search", RawPatternMixin, "``VECTOR_SEARCH`` is a preview feature of SQL Server 2025.",
          "SELECT * FROM VECTOR_SEARCH(TABLE = dbo.t, COLUMN = v, SIMILAR_TO = @q, METRIC = 'cosine', TOP_N = 5) AS s;",
          "Avoid on SQL Server 2022 or earlier.",
          PATTERN=_rx(r"\bVECTOR_SEARCH\s*\("), WHAT="VECTOR_SEARCH (preview, needs PREVIEW_FEATURES)"),
    _make(303, "ss25.create_vector_index", RawPatternMixin, "``CREATE VECTOR INDEX`` is a preview feature of SQL Server 2025.",
          "CREATE VECTOR INDEX ix ON dbo.t (v);", "Avoid on SQL Server 2022 or earlier.",
          PATTERN=_rx(r"\bCREATE\s+VECTOR\s+INDEX\b|\bsys\.vector_indexes\b"), WHAT="Vector index (preview, needs PREVIEW_FEATURES)"),
    _make(304, "ss25.external_model", RawPatternMixin, "``CREATE/ALTER/DROP EXTERNAL MODEL`` is new in SQL Server 2025.",
          "CREATE EXTERNAL MODEL m WITH (LOCATION = 'https://x');", "Avoid on SQL Server 2022 or earlier.",
          PATTERN=_rx(r"\b(?:CREATE|ALTER|DROP)\s+EXTERNAL\s+MODEL\b"), WHAT="EXTERNAL MODEL"),
    _make(305, "ss25.ai_functions", NewFunctionMixin, "``AI_GENERATE_EMBEDDINGS`` and ``AI_GENERATE_CHUNKS`` are new in SQL Server 2025.",
          "SELECT AI_GENERATE_EMBEDDINGS(N'text' USE MODEL m);", "Avoid on SQL Server 2022 or earlier.",
          FUNCTIONS=frozenset({"AI_GENERATE_EMBEDDINGS", "AI_GENERATE_CHUNKS"})),
    _make(306, "ss25.invoke_rest_endpoint", RawPatternMixin, "``sp_invoke_external_rest_endpoint`` is new in SQL Server 2025 (boxed product).",
          "EXEC sp_invoke_external_rest_endpoint @url = N'https://x';", "Call the endpoint from application code on older versions.",
          PATTERN=_rx(r"\bsp_invoke_external_rest_endpoint\b"), WHAT="sp_invoke_external_rest_endpoint"),
    # 400: fuzzy string matching
    _make(401, "ss25.fuzzy_match", NewFunctionMixin, "Fuzzy string matching functions are new in SQL Server 2025.",
          "SELECT EDIT_DISTANCE('a', 'b');", "Use SOUNDEX/DIFFERENCE on older versions.",
          FUNCTIONS=frozenset({"EDIT_DISTANCE", "EDIT_DISTANCE_SIMILARITY", "JARO_WINKLER_DISTANCE", "JARO_WINKLER_SIMILARITY"})),
    # 500: other functions and operators
    _make(501, "ss25.product", NewFunctionMixin, "The ``PRODUCT`` aggregate is new in SQL Server 2025.",
          "SELECT PRODUCT(x) FROM t;", "Use EXP(SUM(LOG(x))) on older versions (watch zeros and negatives).",
          FUNCTIONS=frozenset({"PRODUCT"})),
    _make(502, "ss25.current_date", RawPatternMixin, "``CURRENT_DATE`` is new in SQL Server 2025.",
          "SELECT CURRENT_DATE;", "Use CAST(GETDATE() AS date) on older versions.",
          PATTERN=_rx(r"(?<![\w@#$.])CURRENT_DATE\b(?!\s*\()"), WHAT="CURRENT_DATE"),
    _make(503, "ss25.unistr", NewFunctionMixin, "``UNISTR`` is new in SQL Server 2025.",
          "SELECT UNISTR('\\0041');", "Use NCHAR() on older versions.",
          FUNCTIONS=frozenset({"UNISTR"})),
    _make(504, "ss25.base64", NewFunctionMixin, "``BASE64_ENCODE`` and ``BASE64_DECODE`` are new in SQL Server 2025.",
          "SELECT BASE64_ENCODE(0x41);", "Use CAST ... AS xml / XQuery base64 tricks, or do it in the application.",
          FUNCTIONS=frozenset({"BASE64_ENCODE", "BASE64_DECODE"})),
    _make(505, "ss25.concat_operator", RawPatternMixin, "The ``||`` string concatenation operator is new in SQL Server 2025.",
          "SELECT 'a' || 'b';", "Use + or CONCAT() on older versions.",
          PATTERN=_rx(r"\|\|"), WHAT="The || operator"),
    _make(506, "ss25.substring_two_args", _SubstringTwoArgs, "``SUBSTRING`` without a length argument is new in SQL Server 2025.",
          "SELECT SUBSTRING('abc', 2);", "Pass the length, for example LEN(expr).",
          FUNCTIONS=frozenset({"SUBSTRING"}), FEATURE="Pass the length argument explicitly."),
    # 600: statements and options
    _make(602, "ss25.scoped_config_options", _ScopedConfigOption,
          "Database scoped configuration options added in SQL Server 2025.",
          "ALTER DATABASE SCOPED CONFIGURATION SET PREVIEW_FEATURES = ON;",
          "Leave these options out when deploying to SQL Server 2022 or earlier.",
          PATTERN=_rx(r"\bALTER\s+DATABASE\s+SCOPED\s+CONFIGURATION\s+(?:FOR\s+SECONDARY\s+)?SET\s+(?P<opt>"
                      r"FULLTEXT_INDEX_VERSION|OPTIMIZED_SP_EXECUTESQL|OPTIONAL_PARAMETER_OPTIMIZATION|PREVIEW_FEATURES"
                      r"|READABLE_SECONDARY_TEMPORARY_STATS_AUTO_CREATE|READABLE_SECONDARY_TEMPORARY_STATS_AUTO_UPDATE)\b"),
          FEATURE="PREVIEW_FEATURES also gates preview features, which fail on older servers."),
    _make(604, "ss25.object_id_option", RawPatternMixin,
          "``WITH OBJECT_ID`` on ``CREATE LOGIN`` / ``CREATE USER`` is new in SQL Server 2025.",
          "CREATE LOGIN [a@b.com] FROM EXTERNAL PROVIDER WITH OBJECT_ID = '00000000-0000-0000-0000-000000000000';",
          "Omit OBJECT_ID on SQL Server 2022 or earlier (only plain FROM EXTERNAL PROVIDER exists, and only on Arc-enabled 2022).",
          PATTERN=_rx(r"\bCREATE\s+(?:LOGIN|USER)\b(?:(?!\bCREATE\b|\bGO\b|;)[\s\S])*?\bWITH\b(?:(?!\bCREATE\b|\bGO\b|;)[\s\S])*?\bOBJECT_ID\s*="),
          WHAT="WITH OBJECT_ID on CREATE LOGIN/USER"),
    _make(601, "ss25.abort_query_execution_hint", RawPatternMixin,
          "The ``ABORT_QUERY_EXECUTION`` query hint is new in SQL Server 2025.",
          "EXECUTE sys.sp_query_store_set_hints @query_id = 39, @query_hints = N'OPTION (USE HINT (''ABORT_QUERY_EXECUTION''))';",
          "Avoid on SQL Server 2022 or earlier; the hint is also available on Azure SQL.",
          KEEP_STRINGS=True, PATTERN=_rx(r"\bABORT_QUERY_EXECUTION\b"), WHAT="ABORT_QUERY_EXECUTION hint"),
    _make(603, "ss25.availability_group_options", RawPatternMixin,
          "Availability group ``REMOVE IP`` and ``NONE`` routing URLs are new in SQL Server 2025.",
          "ALTER AVAILABILITY GROUP ag MODIFY REPLICA ON N'r' WITH (SECONDARY_ROLE (READ_ONLY_ROUTING_URL = NONE));",
          "Avoid on SQL Server 2022 or earlier.",
          PATTERN=_rx(r"\bALTER\s+AVAILABILITY\s+GROUP\b(?:(?!\bCREATE\b|\bALTER\b|\bGO\b|;)[\s\S])*?\bREMOVE\s+IP\s*\("
                      r"|\bREAD_(?:ONLY|WRITE)_ROUTING_URL\s*=\s*NONE\b"),
          WHAT="Availability group REMOVE IP / ROUTING_URL = NONE"),
    _make(605, "ss25.zstd_backup_compression", RawPatternMixin,
          "ZSTD backup compression is new in SQL Server 2025.",
          "BACKUP DATABASE d TO DISK = 'x.bak' WITH COMPRESSION (ALGORITHM = ZSTD);",
          "Use MS_XPRESS (the default) on SQL Server 2022 or earlier.",
          KEEP_STRINGS=True,
          PATTERN=_rx(r"\bALGORITHM\s*=\s*ZSTD\b|\bsp_configure\s+N?'backup\s+compression\s+algorithm'\s*,\s*3\b"),
          WHAT="ZSTD backup compression"),
    _make(606, "ss25.ordered_nonclustered_columnstore", RawPatternMixin,
          "``ORDER`` on a nonclustered columnstore index is new in SQL Server 2025.",
          "CREATE NONCLUSTERED COLUMNSTORE INDEX ix ON dbo.t (a, b) ORDER (a);",
          "Omit ORDER, or use an ordered clustered columnstore index (available from SQL Server 2022).",
          PATTERN=_rx(r"\bCREATE\s+(?:NONCLUSTERED\s+)?COLUMNSTORE\s+INDEX\b(?:(?!\bCREATE\b|\bALTER\b|\bGO\b|;)[\s\S])*?\bORDER\s*\("),
          WHAT="Ordered nonclustered columnstore index"),
    _make(607, "ss25.change_event_streaming", RawPatternMixin,
          "Change event streaming procedures and views are a preview feature of SQL Server 2025.",
          "EXEC sys.sp_enable_change_event_stream;",
          "Avoid on SQL Server 2022 or earlier.",
          PATTERN=_rx(r"\b(?:sp|dm)_(?:[a-z_]*_)?change_event_stream\w*"
                      r"|\bsp_(?:enable|disable)_event_stream\b|\bsp_(?:create|drop)_event_stream_group\b"
                      r"|\bsp_(?:add_object_to|remove_object_from)_event_stream_group\b|\bsp_help_event_stream\w*"),
          WHAT="Change event streaming (preview)"),
    _make(608, "ss25.event_session_max_duration", RawPatternMixin,
          "``MAX_DURATION`` on an extended event session is new in SQL Server 2025.",
          "CREATE EVENT SESSION s ON SERVER ADD EVENT sqlserver.sql_statement_completed WITH (MAX_DURATION = 30 MINUTES);",
          "Stop the session yourself on SQL Server 2022 or earlier.",
          PATTERN=_rx(r"\b(?:CREATE|ALTER)\s+EVENT\s+SESSION\b(?:(?!\bCREATE\b|\bALTER\b|\bGO\b|;)[\s\S])*?\bMAX_DURATION\s*="),
          WHAT="Extended event session MAX_DURATION"),
    # 700: collations
    _make(701, "ss25.gb18030_2022_collations", RawPatternMixin,
          "Chinese ``_160`` collations (GB18030-2022) are new in SQL Server 2025.",
          "CREATE TABLE dbo.t (n nvarchar(10) COLLATE Chinese_Simplified_Pinyin_160_CI_AS_SC_UTF8);",
          "Use a version 100 Chinese collation (for example Chinese_PRC_100_CI_AS_SC) on SQL Server 2022 or earlier.",
          PATTERN=_rx(r"\bCOLLATE\s*=?\s*\w+_160_\w+"), WHAT="GB18030-2022 (_160) collation"),
    # 800: deprecated in 2025 (still deploy on older versions, so policy choice)
    _make(801, "ss25.lightweight_pooling", RawPatternMixin,
          "``lightweight pooling`` (fiber mode) is deprecated in SQL Server 2025.",
          "EXEC sp_configure 'lightweight pooling', 1;",
          "Leave lightweight pooling at its default of 0.",
          KEEP_STRINGS=True, PATTERN=_rx(r"\bsp_configure\s+N?'lightweight\s+pooling'"),
          WHAT="lightweight pooling (deprecated)"),
]

RULES = [
    Rule_SSNEW_0101,
    Rule_SSNEW_0102,
    Rule_SSNEW_0103,
    Rule_SSNEW_0104,
    Rule_SSNEW_0105,
    Rule_SSNEW_0106,
    Rule_SSNEW_0107,
] + NEW_RULES


# SQLFluff builds the rule code from the class name, and the plugin part of the name
# cannot contain digits. Override the reported code so violations read SS2025_nnn.
# (The SS25_nnn aliases still work.)
for _rule in RULES:
    _rule.code = "SS2025_" + _rule.code.split("_")[1].lstrip("0")
