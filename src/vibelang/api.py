"""FastAPI app for VibeLang runtime."""

from __future__ import annotations

from fastapi import FastAPI

from .engine import run_vibelang
from .models import InstructionRequest, RunResponse

app = FastAPI(title="VibeLang API", version="0.1.0")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/run", response_model=RunResponse)
def run(request: InstructionRequest) -> RunResponse:
    context = dict(request.context)
    context.setdefault("workspace_dir", ".")
    return run_vibelang(request.instruction, context=context, auto_approve=request.auto_approve)
