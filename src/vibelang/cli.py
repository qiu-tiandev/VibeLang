"""Typer CLI for VibeLang."""

from __future__ import annotations

import json
import py_compile
from datetime import datetime
from pathlib import Path

import typer
from rich.console import Console
from rich.panel import Panel
from rich.progress import BarColumn, Progress, SpinnerColumn, TextColumn, TimeElapsedColumn
from rich.table import Table

from .engine import run_vibelang
from .models import RunResponse
from .normalizer import strip_vl_comments
from .sandbox import compile_script_to_pyc, execute_compiled_script_in_sandbox

app = typer.Typer(help="VibeLang: plain-English to safe Python workflow")
console = Console()


@app.command("run")
def run_command(
    instruction_file: Path = typer.Argument(..., help="Path to a .vl instruction file"),
    run_now: bool = typer.Option(False, "-r", "--run", help="Compile and run immediately"),
    workspace_dir: Path = typer.Option(Path("."), "--workspace-dir", help="Workspace directory"),
    code_output_path: str = typer.Option(
        "generated/vibelang_script.py",
        "--code-output-path",
        help="Relative path for writing generated Python code",
    ),
    log_dir: Path = typer.Option(Path("logs"), "--log-dir", help="Directory for run logs"),
) -> None:
    workspace = workspace_dir.resolve()
    instruction_path = instruction_file.resolve()
    instruction = _read_instruction_from_vl(instruction_path)

    with Progress(
        SpinnerColumn(),
        TextColumn("[bold cyan]{task.description}"),
        BarColumn(bar_width=32),
        TextColumn("{task.completed}/{task.total}"),
        TimeElapsedColumn(),
        console=console,
    ) as progress:
        generate_task = progress.add_task("Generating Python from .vl instruction", total=100)
        generated_response = run_vibelang(
            instruction,
            context={
                "workspace_dir": str(workspace),
                "code_output_path": code_output_path,
            },
            auto_approve=False,
        )
        progress.update(generate_task, completed=100)

        if generated_response.status == "blocked":
            log_path = _write_run_log(generated_response, log_dir=log_dir, workspace=workspace)
            _render_summary(generated_response, log_path=log_path)
            raise typer.Exit(code=1)

        script_rel = _resolve_script_relative_path(generated_response, code_output_path)
        script_path = workspace / script_rel
        if run_now:
            compile_task = progress.add_task("Compiling to .pyc and running", total=100)
            result = execute_compiled_script_in_sandbox(script_path=script_path, workspace=workspace)
            progress.update(compile_task, completed=100)

            artifacts = list(result.artifacts)
            if script_rel not in artifacts:
                artifacts.append(script_rel)

            response = RunResponse(
                status=result.status,
                code=generated_response.code,
                stdout=result.stdout,
                stderr=result.stderr,
                artifacts=sorted(set(artifacts)),
                explanation=generated_response.explanation,
                reason=generated_response.reason,
                plan=generated_response.plan,
            )
            run_command_hint = ""
        else:
            compile_task = progress.add_task("Compiling generated script to .pyc", total=100)
            try:
                pyc_rel = compile_script_to_pyc(script_path=script_path, workspace=workspace)
                progress.update(compile_task, completed=100)
                response = RunResponse(
                    status="ready",
                    code=generated_response.code,
                    artifacts=sorted(set([*generated_response.artifacts, script_rel, pyc_rel])),
                    explanation=generated_response.explanation,
                    reason=generated_response.reason,
                    plan=generated_response.plan,
                )
                run_command_hint = _build_pyc_run_command(workspace=workspace, pyc_rel=pyc_rel)
            except py_compile.PyCompileError as exc:
                progress.update(compile_task, completed=100)
                response = RunResponse(
                    status="error",
                    code=generated_response.code,
                    stderr=str(exc),
                    artifacts=sorted(set([*generated_response.artifacts, script_rel])),
                    explanation=generated_response.explanation,
                    reason=generated_response.reason,
                    plan=generated_response.plan,
                )
                run_command_hint = ""

    log_path = _write_run_log(response, log_dir=log_dir, workspace=workspace)
    _render_summary(response, log_path=log_path)
    if run_command_hint:
        console.print(
            Panel(
                f"Run compiled script with:\n[bold]{run_command_hint}[/bold]",
                title="Execution Skipped",
                border_style="yellow",
            )
        )


def _resolve_script_relative_path(response: RunResponse, code_output_path: str) -> str:
    for artifact in response.artifacts:
        if artifact.endswith(".py"):
            return artifact
    return code_output_path


def _write_run_log(response: RunResponse, log_dir: Path, workspace: Path) -> str:
    log_root = (workspace / log_dir).resolve()
    log_root.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    log_path = log_root / f"vibelang_run_{timestamp}.json"
    log_path.write_text(json.dumps(response.model_dump(), indent=2), encoding="utf-8")
    return str(log_path.relative_to(workspace)).replace("\\", "/")


def _render_summary(response: RunResponse, log_path: str) -> None:
    table = Table(show_header=False, box=None, pad_edge=False)
    table.add_row("Status", response.status)
    table.add_row("Log File", log_path)
    table.add_row("Generated Script", _pick_script_artifact(response.artifacts))
    table.add_row("Artifacts", str(len(response.artifacts)))

    if response.stdout.strip():
        table.add_row("Stdout", f"{len(response.stdout.splitlines())} line(s) captured")
    if response.stderr.strip():
        table.add_row("Stderr", f"{len(response.stderr.splitlines())} line(s) captured")

    if response.status == "success":
        title = "VibeLang Run Complete"
        style = "green"
    elif response.status == "blocked":
        title = "VibeLang Run Blocked"
        style = "yellow"
    else:
        title = "VibeLang Run Finished With Errors"
        style = "red"

    console.print(Panel(table, title=title, border_style=style))


def _pick_script_artifact(artifacts: list[str]) -> str:
    for artifact in artifacts:
        if artifact.endswith(".py"):
            return artifact
    return "n/a"


def _read_instruction_from_vl(path: Path) -> str:
    if path.suffix.lower() != ".vl":
        raise typer.BadParameter("Instruction file must use the .vl extension.")
    if not path.exists() or not path.is_file():
        raise typer.BadParameter("Instruction file was not found.")

    text = strip_vl_comments(path.read_text(encoding="utf-8")).strip()
    if not text:
        raise typer.BadParameter("Instruction file is empty after removing comments.")
    return text


def _build_run_command(
    instruction_file: Path,
    workspace_dir: Path,
    code_output_path: str,
    log_dir: Path,
) -> str:
    return (
        f"python -m vibelang \"{instruction_file}\" -r "
        f"--workspace-dir \"{workspace_dir}\" "
        f"--code-output-path \"{code_output_path}\" "
        f"--log-dir \"{log_dir}\""
    )


def _build_pyc_run_command(workspace: Path, pyc_rel: str) -> str:
    pyc_path = (workspace / pyc_rel).resolve()
    return f"python \"{pyc_path}\""


def main() -> None:
    app()


if __name__ == "__main__":
    main()
