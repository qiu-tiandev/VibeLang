"""Main orchestration pipeline for VibeLang MVP."""

from __future__ import annotations

from pathlib import Path

from .codegen import can_generate_from_ir, generate_python_from_instruction, generate_python_from_ir
from .config import load_settings
from .interpreter.ollama_client import OllamaClient, OllamaConfig
from .interpreter.service import InterpretationService
from .ir_builder import build_ir
from .models import RunResponse
from .normalizer import normalize_input
from .sandbox import execute_compiled_script_in_sandbox
from .safety import check_safety_policy, prefilter_blocks


def run_vibelang(user_text: str, context: dict | None = None, auto_approve: bool = False) -> RunResponse:
    context = context or {}

    normalized = normalize_input(user_text, context)
    blocked_reason = prefilter_blocks(normalized.normalized_text)
    if blocked_reason:
        return RunResponse(status="blocked", reason=blocked_reason)

    settings = load_settings()
    ollama_client = OllamaClient(
        OllamaConfig(
            host=settings.ollama_host,
            model=settings.ollama_model,
            api_key=settings.ollama_api_key,
        )
    )
    interpreter = InterpretationService(ollama_client=ollama_client)
    intent = interpreter.interpret(normalized)

    ir = None
    if intent.actions and not intent.missing_required_fields:
        try:
            ir = build_ir(intent)
        except ValueError:
            ir = None

    if ir is not None and can_generate_from_ir(ir):
        python_code, explanation = generate_python_from_ir(ir)
    else:
        python_code, explanation = generate_python_from_instruction(user_text, ollama_client=ollama_client)

    workspace = Path(context.get("workspace_dir", ".")).resolve()
    code_file = _persist_generated_code(python_code, workspace, context.get("code_output_path"))
    persisted_code_rel = str(code_file.relative_to(workspace)).replace("\\", "/")

    policy = check_safety_policy(ir, python_code) if ir is not None else check_safety_policy_for_code_only(python_code)
    if not policy.allowed:
        return RunResponse(
            status="blocked",
            reason=policy.reason,
            code=python_code,
            explanation=explanation,
            plan=ir,
            artifacts=[persisted_code_rel],
        )

    if not auto_approve:
        return RunResponse(
            status="awaiting_approval",
            code=python_code,
            explanation=explanation,
            plan=ir,
            artifacts=[persisted_code_rel],
        )

    result = execute_compiled_script_in_sandbox(
        script_path=code_file,
        workspace=workspace,
        stdin_text=context.get("stdin_text"),
    )
    artifacts = list(result.artifacts)
    if persisted_code_rel not in artifacts:
        artifacts.append(persisted_code_rel)

    return RunResponse(
        status=result.status,
        code=python_code,
        stdout=result.stdout,
        stderr=result.stderr,
        artifacts=artifacts,
        explanation=explanation,
        plan=ir,
    )


def _persist_generated_code(code: str, workspace: Path, requested_path: str | None) -> Path:
    output_rel = requested_path or "generated/vibelang_script.py"
    output_path = (workspace / output_rel).resolve()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(code.rstrip() + "\n", encoding="utf-8")
    return output_path


def check_safety_policy_for_code_only(python_code: str):
    from .models import IntermediateRepresentation

    return check_safety_policy(IntermediateRepresentation(task="ai_generated_script", steps=[], outputs=[]), python_code)
