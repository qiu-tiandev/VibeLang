"""Input normalization and lightweight preprocessing."""

from __future__ import annotations

import re

from .models import NormalizedInstruction


def strip_vl_comments(user_text: str) -> str:
    cleaned_lines: list[str] = []
    for raw_line in user_text.splitlines():
        line = _strip_comment_from_line(raw_line)
        if line.strip():
            cleaned_lines.append(line.strip())
    return "\n".join(cleaned_lines)


def normalize_input(user_text: str, context: dict | None = None) -> NormalizedInstruction:
    context = context or {}
    cleaned = re.sub(r"\s+", " ", user_text.strip())
    return NormalizedInstruction(
        raw_text=user_text,
        normalized_text=cleaned,
        lower_text=cleaned.lower(),
        context=context,
    )


def _strip_comment_from_line(line: str) -> str:
    idx = line.find("//")
    while idx != -1:
        if idx == 0 or line[idx - 1].isspace():
            return line[:idx]
        idx = line.find("//", idx + 2)
    return line
