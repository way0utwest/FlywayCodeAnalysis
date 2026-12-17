"""SQLFluff plugin: flag T-SQL that needs SQL Server 2025 (17.x)."""
from sqlfluff.core.plugin import hookimpl


@hookimpl
def get_rules():
    # Import here, not at module level, so SQLFluff loads plugins cleanly.
    from .rules import RULES

    return RULES


@hookimpl
def load_default_config():
    return {}


@hookimpl
def get_configs_info():
    return {}
