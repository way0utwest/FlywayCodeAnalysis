"""Shared mixins for the SS22 rules.

Why mixins and not a BaseRule subclass: SQLFluff forces a ``Rule_<Plugin>_<code>``
name on every BaseRule subclass, so shared code lives in plain mixins.

Why text matching: after a statement the tsql dialect cannot parse (``||``,
``CREATE JSON INDEX``, ``ALTER AVAILABILITY GROUP``...), SQLFluff leaves the rest
of the batch unparsed, so parse-based rules would go blind there. The rules
therefore match on the file text with comments, string literals and quoted
identifiers blanked out, and run with ``works_on_unparsable=True``.
"""
import re
from typing import FrozenSet, List, Optional

from sqlfluff.core.rules import LintResult, RuleContext
from sqlfluff.core.rules.crawlers import SegmentSeekerCrawler

_SKIP = (
    "comment", "inline_comment", "block_comment",
    "quoted_literal", "quoted_identifier", "single_quote", "double_quote", "literal",
)


def _msg(what: str, feature: str = "") -> str:
    return f"{what} requires SQL Server 2022 (16.x); it fails on SQL Server 2019 and earlier. {feature}".strip()


_STRING_TYPES = ("quoted_literal", "single_quote", "double_quote", "literal")


def blanked_text(segment, keep_strings=False, keep_quoted=False):
    """Return (text, spans) for ``segment``.

    Comments, string literals and quoted identifiers are replaced by spaces of
    the same length (newlines kept) so offsets and line numbers still line up.
    With ``keep_strings`` string literals are kept (comments are still blanked),
    for features that are written inside a string, such as Query Store hints.
    With ``keep_quoted`` bracketed identifiers are kept too, for names that can
    only be written quoted, such as the ``[##MS_ServerStateReader##]`` roles.
    ``spans`` is a list of (start, end, raw_segment).
    """
    pieces, spans, pos = [], [], 0
    for seg in segment.raw_segments:
        raw = seg.raw
        if seg.is_meta or not raw:
            continue
        keep = not seg.is_type(*_SKIP)
        # tsql types a bare number or '' as "literal" too; only blank quoted ones.
        if seg.is_type("literal") and not raw.lstrip("N")[:1] in ("'", '"'):
            keep = True
        if keep_strings and seg.is_type(*_STRING_TYPES):
            keep = True
        if keep_quoted and seg.is_type("quoted_identifier"):
            keep = True
        text = raw if keep else re.sub(r"\S", " ", raw)
        pieces.append(text)
        spans.append((pos, pos + len(text), seg))
        pos += len(text)
    return "".join(pieces), spans


def _anchor(spans, offset):
    return next((s for a, b, s in spans if a <= offset < b), None)


class RawPatternMixin:
    """Flags regex matches in the (blanked) file text.

    Subclasses set ``PATTERN`` (compiled, case-insensitive), ``WHAT``, ``FEATURE``.
    """

    groups = ("all", "ss22")
    config_keywords: List[str] = []
    crawl_behaviour = SegmentSeekerCrawler({"file"}, works_on_unparsable=True)
    is_fix_compatible = False

    PATTERN = None
    KEEP_STRINGS = False  # True: match inside string literals too
    KEEP_QUOTED = False  # True: match inside [bracketed] identifiers too
    WHAT: str = ""
    FEATURE: str = ""

    def _pattern(self):
        return self.PATTERN

    def _accept(self, text: str, match) -> bool:
        return True

    def _what(self, match) -> str:
        return self.WHAT

    def _eval(self, context: RuleContext) -> Optional[List[LintResult]]:
        text, spans = blanked_text(context.segment, self.KEEP_STRINGS, self.KEEP_QUOTED)
        results = []
        for m in self._pattern().finditer(text):
            if not self._accept(text, m):
                continue
            anchor = _anchor(spans, m.start())
            if anchor is not None:
                results.append(LintResult(anchor=anchor, description=_msg(self._what(m), self.FEATURE)))
        return results or None


class NewFunctionMixin(RawPatternMixin):
    """Flags calls to functions new in SQL Server 2022 (``FUNCTIONS``, upper-case).

    Matches ``NAME(`` unqualified or ``sys.NAME(``, case-insensitive, with
    optional ``[brackets]``. ``dbo.NAME(`` is a user-defined function and is
    ignored, as is a ``CREATE FUNCTION NAME(`` definition.
    """

    FUNCTIONS: FrozenSet[str] = frozenset()
    _compiled = None

    def _pattern(self):
        if self._compiled is None:
            names = "|".join(sorted(self.FUNCTIONS))
            self._compiled = re.compile(
                r"(?<![\w@#$.\]\[])(?:\[?sys\]?\s*\.\s*)?\[?(?P<fn>" + names + r")\]?\s*\(",
                re.IGNORECASE,
            )
        return self._compiled

    def _accept(self, text: str, match) -> bool:
        before = text[: match.start()].rstrip().upper()
        if before.endswith(("FUNCTION", "PROC", "PROCEDURE")):
            return False
        return self._accept_call(text, match)

    def _accept_call(self, text: str, match) -> bool:
        return True

    def _what(self, match) -> str:
        return match.group("fn").upper()


def top_level_commas(text: str, open_paren: int) -> int:
    """Count commas at depth 1 of the parenthesis opening at ``open_paren``."""
    depth = commas = 0
    for ch in text[open_paren:]:
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
            if depth == 0:
                break
        elif ch == "," and depth == 1:
            commas += 1
    return commas
