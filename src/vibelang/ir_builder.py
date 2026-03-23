"""Build and validate intermediate representation (IR) from intent."""

from __future__ import annotations

import re

from .models import IRStep, Intent, IntermediateRepresentation


def build_ir(intent: Intent) -> IntermediateRepresentation:
    if not intent.actions:
        raise ValueError("No actions found in intent")

    steps: list[IRStep] = []

    for action in intent.actions:
        steps.append(IRStep(op=action, args=_step_args(action, intent)))

    task = _derive_task_name(intent)
    outputs = [{"file": intent.outputs["path"]}] if "path" in intent.outputs else []
    return IntermediateRepresentation(task=task, steps=steps, outputs=outputs)


def _step_args(action: str, intent: Intent) -> dict:
    if action == "read_csv":
        return {"path": intent.inputs.get("path")}
    if action == "group_sum":
        return {
            "group_column": intent.transforms.get("group_column"),
            "value_column": intent.transforms.get("value_column"),
        }
    if action == "sort_rows":
        return {
            "column": intent.transforms.get("column"),
            "order": intent.transforms.get("order", "asc"),
        }
    if action == "filter_rows":
        return {"condition": intent.transforms.get("condition")}
    if action == "write_csv":
        return {"path": intent.outputs.get("path")}
    if action == "list_files":
        return {"folder": intent.inputs.get("folder"), "pattern": intent.inputs.get("pattern", "*.txt")}
    if action == "count_words":
        return {}
    if action == "rename_files":
        return {
            "folder": intent.inputs.get("folder"),
            "pattern": intent.inputs.get("pattern"),
            "rename_rule": intent.transforms.get("rename_rule"),
        }
    if action == "fetch_json":
        return {
            "url": intent.inputs.get("url"),
            "allow_network": intent.constraints.get("allow_network", False),
        }
    if action == "read_json_files":
        return {
            "folder": intent.inputs.get("folder"),
            "pattern": intent.inputs.get("pattern", "*.json"),
        }
    if action == "merge_json_records":
        return {}
    if action == "write_json":
        return {"path": intent.outputs.get("path", "output.json")}
    if action == "print_range":
        return {
            "start": intent.transforms.get("start"),
            "end": intent.transforms.get("end"),
        }
    return {}


def _derive_task_name(intent: Intent) -> str:
    joined = "_".join(intent.actions)
    return re.sub(r"[^a-z0-9_]+", "_", joined.lower()).strip("_") or "vibelang_task"
