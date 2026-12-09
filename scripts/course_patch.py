"""
Surgical edits to a course JSON file's raw text.

The class files are hand-formatted (compact lists and objects). Re-saving them with json.dumps rewrites ~200 lines per file, which
buries the real change in a diff nobody can review. These helpers replace only the one string or list that changed, and
`apply_edits` refuses to write unless the result is exactly the data the caller meant.
"""

import json
import re

_DEC = json.JSONDecoder()


def _variant_span(raw: str, group_id: str, variant_id: str) -> int:
    """Index in `raw` just after the variant's own `"id": "<variant_id>"` (inside question_groups, inside the named group)."""
    qg = raw.index('"question_groups"')
    g = re.search(r'"id"\s*:\s*"' + re.escape(group_id) + '"', raw[qg:])
    if not g:
        raise KeyError(f"group {group_id}")
    start = qg + g.end()
    v = re.search(r'"id"\s*:\s*"' + re.escape(variant_id) + '"', raw[start:])
    if not v:
        raise KeyError(f"variant {group_id}/{variant_id}")
    return start + v.end()


def _replace_value(raw: str, after: int, key: str, new_value) -> str:
    """Replace the value of the next `"key": <value>` after index `after`, keeping everything else as it was."""
    m = re.compile(r'"' + re.escape(key) + r'"\s*:\s*').search(raw, after)
    if not m:
        raise KeyError(key)
    _, end = _DEC.raw_decode(raw, m.end())
    text = json.dumps(new_value, ensure_ascii=False)  # lists come out on one line: ["a", "b"], like the hand-written files
    return raw[: m.end()] + text + raw[end:]


def patch_options(raw: str, group_id: str, variant_id: str, options: list[str]) -> str:
    return _replace_value(raw, _variant_span(raw, group_id, variant_id), "options", options)


def patch_explanation(raw: str, group_id: str, variant_id: str, text: str) -> str:
    return _replace_value(raw, _variant_span(raw, group_id, variant_id), "explanation", text)


def apply_edits(raw: str, edits: list[tuple], expected: dict) -> str | None:
    """edits: ("options"|"explanation", group_id, variant_id, new_value). Returns the new raw text, or None if it would not equal `expected`."""
    out = raw
    for kind, gid, vid, value in edits:
        out = patch_options(out, gid, vid, value) if kind == "options" else patch_explanation(out, gid, vid, value)
    return out if json.loads(out) == expected else None

def diff_edits(old_day: dict, new_day: dict) -> list[tuple]:
    """The options and explanations that differ between two versions of the same class."""
    edits: list[tuple] = []
    for go, gn in zip(old_day["question_groups"], new_day["question_groups"]):
        for vo, vn in zip(go["variants"], gn["variants"]):
            if vo.get("options") != vn.get("options"):
                edits.append(("options", go["id"], vo["id"], vn["options"]))
            if vo.get("explanation") != vn.get("explanation"):
                edits.append(("explanation", go["id"], vo["id"], vn["explanation"]))
    return edits


def write_changes(path, raw: str, old_day: dict, new_day: dict) -> bool:
    """Write only the changed strings into the file (keeping its hand formatting and line endings). False if it could not be done safely."""
    crlf = "\r\n" in raw
    text = raw.replace("\r\n", "\n")
    out = apply_edits(text, diff_edits(old_day, new_day), new_day)
    if out is None:
        return False
    path.write_bytes((out.replace("\n", "\r\n") if crlf else out).encode("utf-8"))
    return True
