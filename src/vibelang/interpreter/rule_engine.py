"""Deterministic intent extraction rules for common task patterns."""

from __future__ import annotations

import re

from ..models import Intent, NormalizedInstruction


_CSV_FILE_RE = re.compile(r"([\w\-]+\.csv)", re.IGNORECASE)
_JSON_FILE_RE = re.compile(r"([\w\-]+\.json)", re.IGNORECASE)
_TXT_FOLDER_RE = re.compile(r"in\s+([\w\-/]+)\s+folder", re.IGNORECASE)
_RANGE_LOOP_RE = re.compile(r"loop\s+from\s+(\d+)\s+to\s+(\d+)", re.IGNORECASE)


def extract_rule_intent(n: NormalizedInstruction) -> Intent:
    text = n.lower_text
    intent = Intent(confidence=0.45)

    if "csv" in text and ("total" in text or "sum" in text):
        files = _CSV_FILE_RE.findall(text)
        input_file = files[0] if files else None
        output_file = files[1] if len(files) > 1 else "totals.csv"

        intent.actions = ["read_csv", "group_sum", "write_csv"]
        if input_file:
            intent.inputs["path"] = input_file
        intent.transforms["group_column"] = _extract_group_column(text) or "region"
        intent.transforms["value_column"] = _extract_value_column(text) or "amount"
        intent.outputs["path"] = output_file
        intent.confidence = 0.8

    if "sort" in text and "csv" in text:
        files = _CSV_FILE_RE.findall(text)
        input_file = files[0] if files else None
        output_file = files[1] if len(files) > 1 else "sorted.csv"

        intent.actions = ["read_csv", "sort_rows", "write_csv"]
        if input_file:
            intent.inputs["path"] = input_file
        intent.transforms["column"] = _extract_sort_column(text) or "amount"
        intent.transforms["order"] = "desc" if "desc" in text or "descending" in text else "asc"
        intent.outputs["path"] = output_file
        intent.confidence = max(intent.confidence, 0.78)

    if "word" in text and "txt" in text and "summary.csv" in text:
        folder_match = _TXT_FOLDER_RE.search(text)
        folder = folder_match.group(1) if folder_match else "notes"

        intent.actions = ["list_files", "count_words", "write_csv"]
        intent.inputs.update({"folder": folder, "pattern": "*.txt"})
        intent.outputs["path"] = "summary.csv"
        intent.confidence = max(intent.confidence, 0.85)

    if "json" in text and ("merge" in text or "combine" in text):
        files = _JSON_FILE_RE.findall(text)
        output_file = files[-1] if files else "merged.json"
        folder_match = _TXT_FOLDER_RE.search(text)
        folder = folder_match.group(1) if folder_match else "data"

        intent.actions = ["read_json_files", "merge_json_records", "write_json"]
        intent.inputs.update({"folder": folder, "pattern": "*.json"})
        intent.outputs["path"] = output_file
        intent.confidence = max(intent.confidence, 0.86)

    loop_match = _RANGE_LOOP_RE.search(text)
    if loop_match and ("print" in text or "show" in text):
        start = int(loop_match.group(1))
        end = int(loop_match.group(2))
        intent.actions = ["print_range"]
        intent.transforms["start"] = start
        intent.transforms["end"] = end
        intent.confidence = max(intent.confidence, 0.9)

    if not intent.actions:
        intent.missing_required_fields.append("actions")

    return intent


def _extract_group_column(text: str) -> str | None:
    m = re.search(r"per\s+([a-z_][a-z0-9_]*)", text)
    return m.group(1) if m else None


def _extract_value_column(text: str) -> str | None:
    for col in ("amount", "sales", "total", "price"):
        if col in text:
            return col
    return None


def _extract_sort_column(text: str) -> str | None:
    m = re.search(r"sort\s+.*?\s+by\s+([a-z_][a-z0-9_]*)", text)
    return m.group(1) if m else None
