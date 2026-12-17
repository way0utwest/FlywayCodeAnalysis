"""Flyway custom rules: SQL Server 2019 (SS2019_nnn), 2022 (SS2022_nnn) and 2025 (SS2025_nnn) packs.

Point ``flyway.check.sqlfluffCustomRulesPath`` at this folder. Flyway takes one
plugin package, so this wrapper returns the rules from all three sub-packages.
Run ``python tools/build_flyway_rules.py`` first to copy them into ``ss19/``, ``ss22/`` and ``ss25/``.
"""
from sqlfluff.core.plugin import hookimpl


@hookimpl
def get_rules():
    # Import here, not at module level, so SQLFluff loads the plugin cleanly.
    from .ss19.rules import RULES as RULES_2019
    from .ss22.rules import RULES as RULES_2022
    from .ss25.rules import RULES as RULES_2025

    return RULES_2019 + RULES_2022 + RULES_2025


@hookimpl
def load_default_config():
    return {}


@hookimpl
def get_configs_info():
    return {}
