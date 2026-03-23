"""Prompt templates for Ollama interpretation."""

from __future__ import annotations

from jinja2 import Template


INTENT_PROMPT_TEMPLATE = Template(
    """
You are an intent extractor.
Return strict JSON with fields:
- actions (array)
- inputs (object)
- transforms (object)
- outputs (object)
- constraints (object)
- confidence (number 0 to 1)
- missing_required_fields (array)

User instruction:
{{ instruction }}
""".strip()
)


CODE_PROMPT_TEMPLATE = Template(
    """
You are a Python code generator for a beginner-friendly tool.
Return ONLY Python source code, no markdown, no explanations.

Requirements:
- Generate executable Python 3.12+ code.
- Use multiple lines and readable structure.
- Prefer standard library unless a common package is clearly needed.
- Keep side effects explicit (clear filenames, clear prints).
- Do not use dangerous primitives like eval/exec/os.system/subprocess.

User instruction:
{{ instruction }}
""".strip()
)


def render_intent_prompt(instruction: str) -> str:
    return INTENT_PROMPT_TEMPLATE.render(instruction=instruction)


def render_code_prompt(instruction: str) -> str:
    return CODE_PROMPT_TEMPLATE.render(instruction=instruction)
