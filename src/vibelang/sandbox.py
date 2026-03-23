"""Sandboxed execution wrapper for generated Python code."""

from __future__ import annotations

import py_compile
import subprocess
import sys
import os
from pathlib import Path

from .models import SandboxResult


def execute_in_sandbox(
    python_code: str,
    workspace: Path,
    timeout_seconds: int = 10,
    stdin_text: str | None = None,
) -> SandboxResult:
    workspace = workspace.resolve()
    script_path = workspace / "generated" / "vibelang_script.py"
    script_path.parent.mkdir(parents=True, exist_ok=True)
    script_path.write_text(python_code, encoding="utf-8")
    return execute_compiled_script_in_sandbox(
        script_path=script_path,
        workspace=workspace,
        timeout_seconds=timeout_seconds,
        stdin_text=stdin_text,
    )


def execute_compiled_script_in_sandbox(
    script_path: Path,
    workspace: Path,
    timeout_seconds: int = 10,
    stdin_text: str | None = None,
) -> SandboxResult:
    workspace = workspace.resolve()
    script_path = script_path.resolve()
    before_files = _list_files(workspace)

    pyc_path = script_path.with_suffix(".pyc")
    py_compile.compile(str(script_path), cfile=str(pyc_path), doraise=True)

    stdin_payload = stdin_text if stdin_text is not None else _default_stdin_payload()
    proc_env = dict(os.environ)
    proc_env.setdefault("PYTHONUTF8", "1")
    proc_env.setdefault("PYTHONIOENCODING", "utf-8")

    try:
        proc = subprocess.run(
            [sys.executable, str(pyc_path)],
            cwd=workspace,
            capture_output=True,
            text=True,
            input=stdin_payload,
            timeout=timeout_seconds,
            check=False,
            env=proc_env,
        )
    except subprocess.TimeoutExpired as exc:
        return SandboxResult(status="timeout", stdout=exc.stdout or "", stderr="Execution timed out", artifacts=[])

    after_files = _list_files(workspace)
    artifacts = sorted(list(after_files - before_files))

    pyc_rel = str(pyc_path.relative_to(workspace)).replace("\\", "/")
    if pyc_rel not in artifacts:
        artifacts.append(pyc_rel)

    status = "success" if proc.returncode == 0 else "error"
    return SandboxResult(status=status, stdout=proc.stdout, stderr=proc.stderr, artifacts=sorted(artifacts))


def compile_script_to_pyc(script_path: Path, workspace: Path) -> str:
    workspace = workspace.resolve()
    script_path = script_path.resolve()
    pyc_path = script_path.with_suffix(".pyc")
    py_compile.compile(str(script_path), cfile=str(pyc_path), doraise=True)
    return str(pyc_path.relative_to(workspace)).replace("\\", "/")


def _list_files(root: Path) -> set[str]:
    file_set: set[str] = set()
    for p in root.rglob("*"):
        if p.is_file() and ".git" not in p.parts and "__pycache__" not in p.parts:
            file_set.add(str(p.relative_to(root)).replace("\\", "/"))
    return file_set


def _default_stdin_payload(lines: int = 64) -> str:
    # Provide enough newline-delimited tokens so scripts using input() can proceed without user intervention.
    return "\n".join(f"random_{i}" for i in range(1, lines + 1)) + "\n"
