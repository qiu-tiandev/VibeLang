"""Template-driven Python code generation from IR."""

from __future__ import annotations

from .interpreter.ollama_client import OllamaClient
from .interpreter.prompts import render_code_prompt
from .models import IntermediateRepresentation


_DETERMINISTIC_OP_SEQUENCES: set[tuple[str, ...]] = {
    ("print_range",),
    ("list_files", "count_words", "write_csv"),
    ("read_json_files", "merge_json_records", "write_json"),
    ("read_csv",),
    ("read_csv", "filter_rows"),
    ("read_csv", "sort_rows"),
    ("read_csv", "group_sum"),
    ("read_csv", "write_csv"),
    ("read_csv", "filter_rows", "write_csv"),
    ("read_csv", "sort_rows", "write_csv"),
    ("read_csv", "group_sum", "write_csv"),
}


def can_generate_from_ir(ir: IntermediateRepresentation) -> bool:
    return tuple(step.op for step in ir.steps) in _DETERMINISTIC_OP_SEQUENCES


def generate_python_from_ir(ir: IntermediateRepresentation) -> tuple[str, str]:
    ops = [s.op for s in ir.steps]

    if ops == ["print_range"]:
        return _generate_print_range_script(ir)
    if ops == ["list_files", "count_words", "write_csv"]:
        return _generate_word_count_script(ir)
    if ops == ["read_json_files", "merge_json_records", "write_json"]:
        return _generate_json_merge_script(ir)

    return _generate_dataframe_script(ir)


def _generate_dataframe_script(ir: IntermediateRepresentation) -> tuple[str, str]:
    lines = [
        "import pandas as pd",
        "",
    ]

    for step in ir.steps:
        if step.op == "read_csv":
            lines.append(f"df = pd.read_csv({step.args['path']!r})")
        elif step.op == "filter_rows":
            condition = step.args.get("condition", "")
            lines.append(f"df = df.query({condition!r})")
        elif step.op == "group_sum":
            gcol = step.args["group_column"]
            vcol = step.args["value_column"]
            lines.append(f"df = df.groupby({gcol!r}, as_index=False)[{vcol!r}].sum()")
        elif step.op == "sort_rows":
            col = step.args["column"]
            asc = str(step.args.get("order", "asc")).lower() != "desc"
            lines.append(f"df = df.sort_values({col!r}, ascending={asc})")
        elif step.op == "write_csv":
            path = step.args["path"]
            lines.append(f"df.to_csv({path!r}, index=False)")
            lines.append(f"print('Saved {path}')")
        elif step.op == "fetch_json":
            lines.extend(
                [
                    "import requests",
                    f"resp = requests.get({step.args['url']!r}, timeout=10)",
                    "resp.raise_for_status()",
                    "data = resp.json()",
                    "print('Fetched JSON successfully')",
                ]
            )

    explanation = "Generated Python executes a deterministic data workflow from the validated IR."
    return "\n".join(lines).rstrip() + "\n", explanation


def _generate_word_count_script(ir: IntermediateRepresentation) -> tuple[str, str]:
    list_step = ir.steps[0]
    out_step = ir.steps[2]
    folder = list_step.args["folder"]
    pattern = list_step.args["pattern"]
    out_path = out_step.args["path"]

    code = f"""from pathlib import Path
import csv

rows = []
for p in Path({folder!r}).glob({pattern!r}):
    text = p.read_text(encoding='utf-8', errors='ignore')
    rows.append({{"filename": p.name, "word_count": len(text.split())}})

with open({out_path!r}, 'w', newline='', encoding='utf-8') as f:
    writer = csv.DictWriter(f, fieldnames=['filename', 'word_count'])
    writer.writeheader()
    writer.writerows(rows)

print('Created {out_path}')
"""
    explanation = "Generated Python scans text files, counts words, and writes a summary CSV."
    return code, explanation


def _generate_json_merge_script(ir: IntermediateRepresentation) -> tuple[str, str]:
    read_step = ir.steps[0]
    write_step = ir.steps[2]
    folder = read_step.args["folder"]
    pattern = read_step.args["pattern"]
    output_path = write_step.args["path"]

    code = f'''from pathlib import Path
import json

records = []
for p in Path({folder!r}).glob({pattern!r}):
    with p.open("r", encoding="utf-8") as f:
        payload = json.load(f)
    if isinstance(payload, list):
        records.extend(payload)
    else:
        records.append(payload)

with open({output_path!r}, "w", encoding="utf-8") as f:
    json.dump(records, f, ensure_ascii=False, indent=2)

print(f"Wrote {{len(records)}} records to {output_path}")
'''
    explanation = "Generated Python reads JSON files, merges all records, and writes a JSON output file."
    return code, explanation


def _generate_print_range_script(ir: IntermediateRepresentation) -> tuple[str, str]:
    step = ir.steps[0]
    start = int(step.args.get("start", 1))
    end = int(step.args.get("end", 1))
    inclusive_end = end + 1 if end >= start else end - 1

    code = f'''def main() -> None:
    for i in range({start}, {inclusive_end}):
        print(i)


if __name__ == "__main__":
    main()
'''
    explanation = "Generated Python prints each number in the requested inclusive range."
    return code, explanation


def generate_python_from_instruction(instruction: str, ollama_client: OllamaClient | None = None) -> tuple[str, str]:
    generation_error = ""
    if ollama_client is not None:
        try:
            prompt = render_code_prompt(instruction)
            ai_code = _strip_code_fences(ollama_client.generate_code(prompt))
            if ai_code and "\n" in ai_code:
                return ai_code.rstrip() + "\n", "Generated Python code directly from AI interpretation of the instruction."
        except Exception as exc:
            generation_error = f"AI generation failed: {exc}"

    fallback = f'''"""Fallback script generated when structured interpretation is incomplete."""

def main() -> None:
    print("VibeLang could not produce a structured plan, so this fallback script was created.")
    print("Original instruction:")
    print({instruction!r})


if __name__ == "__main__":
    main()
'''
    if generation_error:
        return fallback, f"Generated a safe fallback Python script from the instruction. {generation_error}"
    return fallback, "Generated a safe fallback Python script from the instruction."


def _strip_code_fences(text: str) -> str:
    cleaned = text.strip()
    if cleaned.startswith("```"):
        lines = cleaned.splitlines()
        if lines and lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        cleaned = "\n".join(lines).strip()
    return cleaned
