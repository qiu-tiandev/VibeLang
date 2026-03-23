"""Pydantic schemas for VibeLang pipeline."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field


ActionName = Literal[
    "read_csv",
    "filter_rows",
    "group_sum",
    "sort_rows",
    "write_csv",
    "list_files",
    "read_text",
    "count_words",
    "rename_files",
    "fetch_json",
    "read_json_files",
    "merge_json_records",
    "write_json",
    "print_range",
]


class InstructionRequest(BaseModel):
    instruction: str = Field(min_length=1)
    context: dict[str, Any] = Field(default_factory=dict)
    auto_approve: bool = False


class NormalizedInstruction(BaseModel):
    raw_text: str
    normalized_text: str
    lower_text: str
    context: dict[str, Any] = Field(default_factory=dict)


class Intent(BaseModel):
    actions: list[str] = Field(default_factory=list)
    inputs: dict[str, Any] = Field(default_factory=dict)
    transforms: dict[str, Any] = Field(default_factory=dict)
    outputs: dict[str, Any] = Field(default_factory=dict)
    constraints: dict[str, Any] = Field(default_factory=dict)
    confidence: float = 0.0
    missing_required_fields: list[str] = Field(default_factory=list)


class IRStep(BaseModel):
    op: str
    args: dict[str, Any] = Field(default_factory=dict)


class IntermediateRepresentation(BaseModel):
    task: str
    steps: list[IRStep]
    outputs: list[dict[str, Any]] = Field(default_factory=list)


class PolicyReport(BaseModel):
    allowed: bool
    reason: str = ""


class SandboxResult(BaseModel):
    status: Literal["success", "error", "timeout"]
    stdout: str = ""
    stderr: str = ""
    artifacts: list[str] = Field(default_factory=list)


class RunResponse(BaseModel):
    status: str
    code: str = ""
    stdout: str = ""
    stderr: str = ""
    artifacts: list[str] = Field(default_factory=list)
    explanation: str = ""
    questions: list[str] = Field(default_factory=list)
    reason: str = ""
    plan: IntermediateRepresentation | None = None
