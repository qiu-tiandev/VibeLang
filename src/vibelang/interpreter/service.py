"""Hybrid interpretation service: Ollama + deterministic rules."""

from __future__ import annotations

from ..models import Intent, NormalizedInstruction
from .ollama_client import OllamaClient
from .prompts import render_intent_prompt
from .rule_engine import extract_rule_intent


_KNOWN_REQUIRED_ARGS: dict[str, tuple[str, ...]] = {
    "read_csv": ("path",),
    "group_sum": ("group_column", "value_column"),
    "sort_rows": ("column", "order"),
    "filter_rows": ("condition",),
    "write_csv": ("path",),
    "list_files": ("folder", "pattern"),
    "rename_files": ("folder", "pattern", "rename_rule"),
    "fetch_json": ("url",),
    "read_json_files": ("folder", "pattern"),
    "write_json": ("path",),
    "print_range": ("start", "end"),
}


class InterpretationService:
    def __init__(self, ollama_client: OllamaClient | None = None) -> None:
        self._ollama_client = ollama_client

    def interpret(self, normalized: NormalizedInstruction) -> Intent:
        rule_intent = extract_rule_intent(normalized)
        ollama_intent = Intent()

        if self._ollama_client is not None:
            try:
                prompt = render_intent_prompt(normalized.normalized_text)
                raw = self._ollama_client.extract_intent(prompt)
                ollama_intent = Intent.model_validate(raw)
            except Exception:
                ollama_intent = Intent()

        return _merge_intents(rule_intent, ollama_intent)


def _merge_intents(rule_intent: Intent, ollama_intent: Intent) -> Intent:
    merged = Intent(
        actions=ollama_intent.actions or rule_intent.actions,
        inputs={**rule_intent.inputs, **ollama_intent.inputs},
        transforms={**rule_intent.transforms, **ollama_intent.transforms},
        outputs={**rule_intent.outputs, **ollama_intent.outputs},
        constraints={**rule_intent.constraints, **ollama_intent.constraints},
        confidence=max(rule_intent.confidence, ollama_intent.confidence),
        missing_required_fields=list({*rule_intent.missing_required_fields, *ollama_intent.missing_required_fields}),
    )

    if not merged.actions:
        merged.missing_required_fields.append("actions")

    for action in merged.actions:
        args = _args_for_action(action, merged)
        for arg in _KNOWN_REQUIRED_ARGS.get(action, ()): 
            if args.get(arg) in (None, ""):
                merged.missing_required_fields.append(f"{action}.{arg}")

    merged.missing_required_fields = sorted(set(merged.missing_required_fields))
    return merged


def _args_for_action(action: str, intent: Intent) -> dict:
    if action in {"read_csv", "write_csv"}:
        if action == "read_csv":
            return {"path": intent.inputs.get("path")}
        return {"path": intent.outputs.get("path")}
    if action == "group_sum":
        return {
            "group_column": intent.transforms.get("group_column"),
            "value_column": intent.transforms.get("value_column"),
        }
    if action == "sort_rows":
        return {
            "column": intent.transforms.get("column"),
            "order": intent.transforms.get("order"),
        }
    if action == "filter_rows":
        return {"condition": intent.transforms.get("condition")}
    if action == "list_files":
        return {
            "folder": intent.inputs.get("folder"),
            "pattern": intent.inputs.get("pattern"),
        }
    if action == "rename_files":
        return {
            "folder": intent.inputs.get("folder"),
            "pattern": intent.inputs.get("pattern"),
            "rename_rule": intent.transforms.get("rename_rule"),
        }
    if action == "fetch_json":
        return {"url": intent.inputs.get("url")}
    if action == "read_json_files":
        return {
            "folder": intent.inputs.get("folder"),
            "pattern": intent.inputs.get("pattern"),
        }
    if action == "write_json":
        return {"path": intent.outputs.get("path")}
    if action == "merge_json_records":
        return {}
    if action == "print_range":
        return {
            "start": intent.transforms.get("start"),
            "end": intent.transforms.get("end"),
        }
    return {}
