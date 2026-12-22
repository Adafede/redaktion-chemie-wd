"""QuickStatements 3.0 (V1 syntax) formatting and strict validation helpers.

Grammar mirrors wikimediabrasil/quickstatements3/src/core/parsers/v1.py.
"""

from __future__ import annotations

import re
import urllib.parse
from pathlib import Path
from typing import Iterable, List, Optional, Tuple

ENTITY_RE = re.compile(r"^[QPLM]\d+(?:-[FS]\d+)?$")
ITEM_RE = re.compile(r"^Q\d+$")
PROP_RE = re.compile(r"^P\d+$")
SOURCE_RE = re.compile(r"^!?S\d+$")
LABEL_DESC_SITE_RE = re.compile(r"^[LDS][a-zA-Z0-9_-]+$")
ALIAS_RE = re.compile(r"^A[a-zA-Z0-9_-]+$")
VALID_RANKS = {"R-", "R0", "R+", "Rdeprecated", "Rnormal", "Rpreferred"}
TIME_RE = re.compile(r"^[+-]\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z/(?:[0-9]|1[0-4])$")
LANG_STRING_RE = re.compile(r'^[a-zA-Z0-9_-]+:"(?:\\.|[^"\\])*"$')
QUOTED_STRING_RE = re.compile(r'^"(?:\\.|[^"\\])*"$')
QUANTITY_RE = re.compile(r"^[+-]?\d+(?:\.\d+)?(?:~\d+(?:\.\d+)?)?(?:U\d+)?$")
COORD_RE = re.compile(r"^@-?\d+(?:\.\d+)?/-?\d+(?:\.\d+)?$")
SPECIAL_VALUES = {"somevalue", "novalue"}
SPECIAL_OPS = {
    "CREATE",
    "CREATE_PROPERTY",
    "MERGE",
    "-STATEMENT",
    "REMOVE_QUAL",
    "REMOVE_REF",
    "REMOVE_REF_BLOCK",
    "SWITCH_VALUE",
    "SWITCH_PROPERTY",
    "SWITCH_PROPERTY_AND_VALUE",
}


def _fmt_summary(summary: Optional[str]) -> str:
    if not summary:
        return ""
    clean = summary.replace("/*", "").replace("*/", "").strip()
    return f" /* {clean} */"


def _quote(val: str) -> str:
    return '"' + val.replace("\\", "\\\\").replace('"', '\\"') + '"'


def qs_add(
    entity: str,
    prop: str,
    value: str,
    qualifiers: Optional[Iterable[Tuple[str, str]]] = None,
    references: Optional[Iterable[Tuple[str, str]]] = None,
    rank: Optional[str] = None,
    summary: Optional[str] = None,
) -> str:
    """Format an ADD statement command."""
    parts = [entity, prop, value]
    if rank:
        parts.append(rank)
    if qualifiers:
        for k, v in qualifiers:
            parts.extend([k, v])
    if references:
        for k, v in references:
            parts.extend([k, v])
    return "|".join(parts) + _fmt_summary(summary)


def qs_remove(
    entity: str,
    prop: str,
    value: str,
    summary: Optional[str] = None,
) -> str:
    """Format a REMOVE statement-by-value command."""
    return f"-{entity}|{prop}|{value}" + _fmt_summary(summary)


def qs_deprecate(
    entity: str,
    prop: str,
    value: str,
    qualifiers: Optional[Iterable[Tuple[str, str]]] = None,
    references: Optional[Iterable[Tuple[str, str]]] = None,
    summary: Optional[str] = None,
) -> str:
    """Format a deprecated-rank statement command (QS3 V1 R- syntax)."""
    return qs_add(
        entity=entity,
        prop=prop,
        value=value,
        qualifiers=qualifiers,
        references=references,
        rank="R-",
        summary=summary,
    )


def qs_label(entity: str, lang: str, text: str, summary: Optional[str] = None) -> str:
    """Format a label command (L<lang>)."""
    return f"{entity}|L{lang}|{_quote(text)}" + _fmt_summary(summary)


def qs_alias(entity: str, lang: str, text: str, summary: Optional[str] = None) -> str:
    """Format an alias command (A<lang>)."""
    return f"{entity}|A{lang}|{_quote(text)}" + _fmt_summary(summary)


def qs_merge(item_a: str, item_b: str, summary: Optional[str] = None) -> str:
    """Format a MERGE command with lower-numbered QID first (QS3 target)."""
    if not (ITEM_RE.match(item_a) and ITEM_RE.match(item_b)):
        raise ValueError(f"Invalid QIDs for MERGE: {item_a}, {item_b}")
    id_a, id_b = int(item_a[1:]), int(item_b[1:])
    if id_a == id_b:
        raise ValueError(f"Cannot merge item into itself: {item_a}")
    q_low, q_high = (item_a, item_b) if id_a < id_b else (item_b, item_a)
    return f"MERGE|{q_low}|{q_high}" + _fmt_summary(summary)


def qs3_batch_url(commands: Iterable[str]) -> str:
    """Build a QuickStatements 3.0 New Batch URL for small batches."""
    joined = "||".join(line.strip() for line in commands if line.strip())
    return "https://qs-dev.toolforge.org/batch/new?v1=" + urllib.parse.quote(joined, safe="")


def _is_valid_value(val: str) -> bool:
    if val in SPECIAL_VALUES:
        return True
    if ENTITY_RE.match(val):
        return True
    if QUOTED_STRING_RE.match(val):
        return True
    if LANG_STRING_RE.match(val):
        return True
    if TIME_RE.match(val):
        return True
    if QUANTITY_RE.match(val):
        return True
    if COORD_RE.match(val):
        return True
    return False


def _split_qs_line(line: str) -> Tuple[Optional[List[str]], Optional[str], Optional[str]]:
    """Mirror QS3 v1.py placeholder-preserving split and /* summary */ extraction."""
    placeholder_prefix = "___QSTS3_PH_"
    placeholders: List[str] = []

    def repl(match: re.Match[str]) -> str:
        idx = len(placeholders)
        placeholders.append(match.group(0))
        return f"{placeholder_prefix}{idx}___"

    # Match double-quoted strings or /* ... */ comments
    quoted_pattern = r'"(?:\\.|[^"\\])*"|\/\*.*?\*\/'
    masked = re.sub(quoted_pattern, repl, line, flags=re.DOTALL)

    # Check for unbalanced quotes or unclosed comments after masking
    if '"' in masked:
        return None, None, "Unbalanced double quote"
    if "/*" in masked or "*/" in masked:
        return None, None, "Unclosed or stray /* */ comment"

    def restore(text: str) -> str:
        return re.sub(
            rf"{placeholder_prefix}(\d+)___",
            lambda m: placeholders[int(m.group(1))],
            text,
        )

    summary = None
    m_sum = re.search(rf"^(.*?)\s*({placeholder_prefix}\d+___)\s*$", masked)
    if m_sum:
        candidate = restore(m_sum.group(2))
        if candidate.startswith("/*") and candidate.endswith("*/"):
            summary = candidate[2:-2].strip()
            masked = m_sum.group(1)

    if "||" in masked:
        return None, None, "Multiple commands on one line ('||') are not allowed in .qs files"

    raw_els = masked.replace("|", "\t").split("\t")
    elements = [restore(el.strip()) for el in raw_els if el.strip()]
    return elements, summary, None


def validate_qs_file(path: str | Path) -> Tuple[bool, List[str], int]:
    """Validate a QuickStatements 3.0 V1 file strictly.

    Returns (ok, errors, command_count).
    """
    p = Path(path)
    if not p.exists():
        return False, [f"File does not exist: {p}"], 0

    lines = p.read_text(encoding="utf-8").splitlines()
    errors: List[str] = []
    count = 0

    for lineno, raw_line in enumerate(lines, start=1):
        line = raw_line.strip()
        if not line:
            continue
        count += 1

        if line.startswith("#"):
            errors.append(f"Line {lineno}: '#' comment lines are forbidden in QuickStatements 3.0 files")
            continue

        elements, _summary, split_err = _split_qs_line(line)
        if split_err or not elements:
            errors.append(f"Line {lineno}: {split_err or 'Empty command'}")
            continue

        first = elements[0]
        first_upper = first.upper()

        if first_upper == "MERGE":
            if len(elements) != 3:
                errors.append(f"Line {lineno}: MERGE must have 3 columns, got {len(elements)}")
                continue
            q1, q2 = elements[1], elements[2]
            if not (ITEM_RE.match(q1) and ITEM_RE.match(q2)):
                errors.append(f"Line {lineno}: MERGE items invalid ({q1}, {q2})")
                continue
            if int(q1[1:]) >= int(q2[1:]):
                errors.append(f"Line {lineno}: MERGE must put lower QID first ({q1} vs {q2})")
            continue

        if first_upper in SPECIAL_OPS:
            if first_upper == "CREATE" and len(elements) != 1:
                errors.append(f"Line {lineno}: CREATE must have 1 column")
            continue

        # Statement / label / description / alias / sitelink (optional leading '-')
        entity = first[1:] if first.startswith("-") else first
        if not ENTITY_RE.match(entity):
            errors.append(f"Line {lineno}: Invalid entity '{first}'")
            continue

        if len(elements) < 3:
            errors.append(f"Line {lineno}: Command needs at least 3 columns, got {len(elements)}")
            continue

        pred = elements[1]
        val = elements[2]

        if ALIAS_RE.match(pred):
            for el in elements[2:]:
                if not QUOTED_STRING_RE.match(el):
                    errors.append(f"Line {lineno}: Alias value must be quoted string, got {el!r}")
            continue

        if LABEL_DESC_SITE_RE.match(pred):
            if len(elements) != 3:
                errors.append(f"Line {lineno}: {pred} must have exactly 3 columns, got {len(elements)}")
            if not QUOTED_STRING_RE.match(val):
                errors.append(f"Line {lineno}: {pred} value must be quoted string, got {val!r}")
            continue

        if not PROP_RE.match(pred):
            errors.append(f"Line {lineno}: Invalid property '{pred}'")
            continue

        if not _is_valid_value(val):
            errors.append(f"Line {lineno}: Invalid value '{val}'")
            continue

        idx = 3
        if len(elements) >= 4 and elements[3] in VALID_RANKS:
            idx = 4

        if (len(elements) - idx) % 2 != 0:
            errors.append(f"Line {lineno}: Trailing unpaired qualifier/reference token in {elements[idx:]}")
            continue

        while idx + 1 < len(elements):
            k, v = elements[idx], elements[idx + 1]
            if not (PROP_RE.match(k) or SOURCE_RE.match(k)):
                errors.append(f"Line {lineno}: Invalid qualifier/source key '{k}'")
            if not _is_valid_value(v):
                errors.append(f"Line {lineno}: Invalid qualifier/source value '{v}'")
            idx += 2

    return len(errors) == 0, errors, count


def parse_simple_command(line: str) -> Optional[dict]:
    """Parse a validated QS3 V1 line into a structured dict for verification scripts."""
    elements, summary, err = _split_qs_line(line.strip())
    if err or not elements:
        return None
    first = elements[0]
    if first.upper() == "MERGE":
        return {"op": "merge", "item1": elements[1], "item2": elements[2], "summary": summary, "raw": line}
    action = "remove" if first.startswith("-") else "add"
    entity = first[1:] if first.startswith("-") else first
    pred = elements[1]
    val = elements[2]
    if ALIAS_RE.match(pred):
        return {
            "op": f"{action}_alias",
            "entity": entity,
            "lang": pred[1:],
            "value": _unquote(val),
            "summary": summary,
            "raw": line,
        }
    if LABEL_DESC_SITE_RE.match(pred):
        kind = {"L": "label", "D": "description", "S": "sitelink"}[pred[0]]
        return {
            "op": f"{action}_{kind}",
            "entity": entity,
            "lang": pred[1:],
            "value": _unquote(val),
            "summary": summary,
            "raw": line,
        }
    rank = None
    idx = 3
    if len(elements) >= 4 and elements[3] in VALID_RANKS:
        rank = {
            "R-": "deprecated",
            "R0": "normal",
            "R+": "preferred",
            "Rdeprecated": "deprecated",
            "Rnormal": "normal",
            "Rpreferred": "preferred",
        }[elements[3]]
        idx = 4
    qualifiers = []
    references = []
    while idx + 1 < len(elements):
        k, v = elements[idx], elements[idx + 1]
        if k.startswith("P"):
            qualifiers.append((k, _unquote(v) if QUOTED_STRING_RE.match(v) else v))
        else:
            references.append((k, _unquote(v) if QUOTED_STRING_RE.match(v) else v))
        idx += 2
    op = "deprecate" if (action == "add" and rank == "deprecated") else action
    return {
        "op": op,
        "entity": entity,
        "property": pred,
        "value": _unquote(val) if QUOTED_STRING_RE.match(val) else val,
        "rank": rank,
        "qualifiers": qualifiers,
        "references": references,
        "summary": summary,
        "raw": line,
    }


def _unquote(s: str) -> str:
    if len(s) >= 2 and s[0] == '"' and s[-1] == '"':
        return s[1:-1].replace('\\"', '"').replace("\\\\", "\\")
    return s


def write_qs_file(path: str | Path, commands: Iterable[str]) -> Tuple[int, bool, List[str]]:
    """Write commands to a .qs file and validate immediately."""
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    clean_lines = [c.strip() for c in commands if c.strip()]
    p.write_text("\n".join(clean_lines) + ("\n" if clean_lines else ""), encoding="utf-8")
    ok, errs, count = validate_qs_file(p)
    return count, ok, errs


if __name__ == "__main__":
    import sys

    if len(sys.argv) < 2:
        print("Usage: python3 qs_utils.py <file1.qs> [file2.qs ...]")
        sys.exit(1)
    all_ok = True
    for fp in sys.argv[1:]:
        ok, errs, count = validate_qs_file(fp)
        print(f"{fp}: {'OK' if ok else 'FAIL'} ({count} commands)")
        for e in errs:
            print("  ERROR:", e)
        all_ok = all_ok and ok
    sys.exit(0 if all_ok else 1)
