"""Safety checks for prefilter and generated code policy."""

from __future__ import annotations

import re
from pathlib import Path

from .models import IntermediateRepresentation, PolicyReport

_DANGEROUS_REQUEST_PATTERNS = [
    r"\brm\s+-rf\b",
    r"\bformat\s+disk\b",
    r"\bdelete\s+system32\b",
    r"\bdisable\s+security\b",
    r"\bcredential\s+dump\b",
]

_DISALLOWED_CODE_TOKENS = [
    "os.system(",
    "subprocess.",
    "eval(",
    "exec(",
    "__import__(",
    "shutil.rmtree",
]


def prefilter_blocks(text: str) -> str | None:
    for pattern in _DANGEROUS_REQUEST_PATTERNS:
        if re.search(pattern, text, flags=re.IGNORECASE):
            return "Request appears to contain a risky operation and was blocked."
    return None


def check_safety_policy(ir: IntermediateRepresentation, python_code: str) -> PolicyReport:
    for token in _DISALLOWED_CODE_TOKENS:
        if token in python_code:
            return PolicyReport(allowed=False, reason=f"Generated code contains disallowed token: {token}")

    for step in ir.steps:
        if step.op == "fetch_json" and not step.args.get("allow_network", False):
            return PolicyReport(allowed=False, reason="Network operations are disabled unless explicitly opted in.")

    return PolicyReport(allowed=True)


def ensure_path_within_workspace(path_value: str, workspace: Path) -> bool:
    candidate = (workspace / path_value).resolve() if not Path(path_value).is_absolute() else Path(path_value).resolve()
    try:
        candidate.relative_to(workspace.resolve())
    except ValueError:
        return False
    return True
