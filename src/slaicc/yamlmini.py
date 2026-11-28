"""Minimal YAML reader/writer (stdlib-only) for slaicc (NFR-7).

Supports the small subset the catalog/plan files use:
- mappings (key: value), nested by indentation,
- block sequences (``- item``), including sequences of mappings,
- scalars: str, int, float, bool, null, and quoted strings,
- inline empty collections ``[]`` and ``{}``,
- ``#`` line comments.

This is NOT a general YAML parser. It is a tiny, auditable helper so the core
stays dependency-free. Files it must read are kept simple on purpose.
"""

from __future__ import annotations

from typing import Any


class YamlError(ValueError):
    pass


def _parse_scalar(tok: str) -> Any:
    tok = tok.strip()
    if tok in ("", "~") or tok.lower() == "null":
        return None
    if tok == "[]":
        return []
    if tok == "{}":
        return {}
    if len(tok) >= 2 and tok[0] in "\"'" and tok[-1] == tok[0]:
        return tok[1:-1]
    low = tok.lower()
    if low == "true":
        return True
    if low == "false":
        return False
    try:
        return int(tok)
    except ValueError:
        pass
    try:
        return float(tok)
    except ValueError:
        pass
    return tok


def _strip_comment(line: str) -> str:
    out = []
    quote = None
    for ch in line:
        if quote:
            out.append(ch)
            if ch == quote:
                quote = None
        elif ch in "\"'":
            quote = ch
            out.append(ch)
        elif ch == "#":
            break
        else:
            out.append(ch)
    return "".join(out).rstrip()


def _indent(line: str) -> int:
    return len(line) - len(line.lstrip(" "))


def _is_mapping_entry(body: str) -> bool:
    """True if `body` is a ``key: value`` or ``key:`` entry (colon then space/EOL).

    A bare scalar like ``read:claims`` (no space after the colon) is NOT a
    mapping entry, matching YAML's rule.
    """
    if body[:1] in "\"'":
        return False
    i = 0
    quote = None
    while i < len(body):
        ch = body[i]
        if quote:
            if ch == quote:
                quote = None
        elif ch in "\"'":
            quote = ch
        elif ch == ":":
            nxt = body[i + 1 : i + 2]
            if nxt == "" or nxt == " ":
                return True
        i += 1
    return False


def loads(text: str) -> Any:
    lines: list[tuple[int, str]] = []
    for raw in text.splitlines():
        stripped = _strip_comment(raw)
        if stripped.strip() == "":
            continue
        lines.append((_indent(stripped), stripped.strip()))
    if not lines:
        return {}
    return _parse_block(lines, 0, len(lines), lines[0][0])


def _parse_block(lines: list[tuple[int, str]], start: int, end: int, indent: int) -> Any:
    if start >= end:
        return None
    if lines[start][1].startswith("-"):
        return _parse_sequence(lines, start, end, indent)
    return _parse_mapping(lines, start, end, indent)


def _block_end(lines, start, end, indent) -> int:
    """Index of the first line at or below `indent` after `start`."""
    j = start
    while j < end and lines[j][0] >= indent:
        j += 1
    return j


def _parse_sequence(lines, start, end, indent) -> list[Any]:
    seq: list[Any] = []
    i = start
    while i < end:
        cur_indent, content = lines[i]
        if cur_indent != indent or not content.startswith("-"):
            break
        body = content[1:].strip()
        # Gather any deeper child lines belonging to this item.
        child_start = i + 1
        child_end = _block_end(lines, child_start, end, indent + 1)
        if body == "":
            seq.append(_parse_block(lines, child_start, child_end, lines[child_start][0]))
            i = child_end
        elif _is_mapping_entry(body):
            # Sequence of mappings: the inline "key: value" is the first entry of
            # the item map; following deeper lines belong to the same map.
            key, _, rest = body.partition(":")
            item: dict[str, Any] = {}
            if rest.strip() == "" and child_start < child_end:
                item[key.strip()] = _parse_block(
                    lines, child_start, child_end, lines[child_start][0]
                )
            else:
                item[key.strip()] = _parse_scalar(rest)
            if child_start < child_end:
                rest_map = _parse_mapping(lines, child_start, child_end, lines[child_start][0])
                if rest.strip() != "":
                    for k, v in rest_map.items():
                        item[k] = v
            seq.append(item)
            i = child_end
        else:
            seq.append(_parse_scalar(body))
            i = child_end if child_end > child_start else i + 1
    return seq


def _parse_mapping(lines, start, end, indent) -> dict[str, Any]:
    mapping: dict[str, Any] = {}
    i = start
    while i < end:
        cur_indent, content = lines[i]
        if cur_indent != indent or content.startswith("-"):
            break
        if ":" not in content:
            raise YamlError(f"expected 'key: value' at: {content!r}")
        key, _, rest = content.partition(":")
        key = key.strip()
        rest = rest.strip()
        if rest == "":
            child_start = i + 1
            child_end = _block_end(lines, child_start, end, indent + 1)
            if child_start < child_end:
                mapping[key] = _parse_block(
                    lines, child_start, child_end, lines[child_start][0]
                )
                i = child_end
            else:
                mapping[key] = None
                i += 1
        else:
            mapping[key] = _parse_scalar(rest)
            i += 1
    return mapping


def _dump_scalar(value: Any) -> str:
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (int, float)):
        return str(value)
    s = str(value)
    if s == "" or any(c in s for c in ":#") or s.strip() != s:
        return f'"{s}"'
    return s


def dumps(obj: Any, indent: int = 0) -> str:
    pad = " " * indent
    lines: list[str] = []
    if isinstance(obj, dict):
        if not obj:
            return f"{pad}{{}}"
        for k, v in obj.items():
            if isinstance(v, dict) and v:
                lines.append(f"{pad}{k}:")
                lines.append(dumps(v, indent + 2))
            elif isinstance(v, list) and v:
                lines.append(f"{pad}{k}:")
                for item in v:
                    if isinstance(item, dict):
                        body = dumps(item, indent + 4)
                        lines.append(f"{pad}  -\n{body}")
                    else:
                        lines.append(f"{pad}  - {_dump_scalar(item)}")
            elif isinstance(v, list):
                lines.append(f"{pad}{k}: []")
            elif isinstance(v, dict):
                lines.append(f"{pad}{k}: {{}}")
            else:
                lines.append(f"{pad}{k}: {_dump_scalar(v)}")
    else:
        lines.append(f"{pad}{_dump_scalar(obj)}")
    return "\n".join(lines)


__all__ = ["loads", "dumps", "YamlError"]
