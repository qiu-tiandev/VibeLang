"""Allowed operation registry for VibeLang MVP."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ActionSpec:
    name: str
    required_args: tuple[str, ...]
    side_effect: bool = False


ACTION_SPECS: dict[str, ActionSpec] = {
    "read_csv": ActionSpec("read_csv", ("path",)),
    "filter_rows": ActionSpec("filter_rows", ("condition",)),
    "group_sum": ActionSpec("group_sum", ("group_column", "value_column")),
    "sort_rows": ActionSpec("sort_rows", ("column", "order")),
    "write_csv": ActionSpec("write_csv", ("path",), side_effect=True),
    "list_files": ActionSpec("list_files", ("folder", "pattern")),
    "read_text": ActionSpec("read_text", ()),
    "count_words": ActionSpec("count_words", ()),
    "rename_files": ActionSpec("rename_files", ("folder", "pattern", "rename_rule"), side_effect=True),
    "fetch_json": ActionSpec("fetch_json", ("url",)),
    "read_json_files": ActionSpec("read_json_files", ("folder", "pattern")),
    "merge_json_records": ActionSpec("merge_json_records", ()),
    "write_json": ActionSpec("write_json", ("path",), side_effect=True),
    "print_range": ActionSpec("print_range", ("start", "end")),
}


def is_allowed_action(action: str) -> bool:
    return action in ACTION_SPECS


def required_args(action: str) -> tuple[str, ...]:
    spec = ACTION_SPECS.get(action)
    return spec.required_args if spec else ()
