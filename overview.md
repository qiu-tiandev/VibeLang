# VibeLang Overview

## What VibeLang Is
VibeLang is a beginner-friendly programming system where users write instructions in plain English, and the system converts those instructions into runnable code.

For the first version, VibeLang uses **Python** as the primary target language because Python is readable, widely used, and easy for beginners to inspect and learn from.

VibeLang uses **Ollama** as the interpreter engine for natural-language understanding in the MVP.

## Why VibeLang Exists
Many people have useful automation ideas but get blocked by syntax, setup, and unfamiliar programming rules. VibeLang exists to reduce that barrier.

It aims to:
- Let beginners start with natural language instead of strict syntax.
- Help students connect human intent to real source code.
- Let non-technical users automate small repetitive tasks.
- Give developers a controlled natural-language interface for rapid prototyping.

## Who It Is For
| Audience | What They Need | How VibeLang Helps |
|---|---|---|
| Complete beginners | A way to start without memorizing syntax | Accepts plain English and explains generated code |
| Students | Understanding how ideas map to code | Shows both intent and generated Python side by side |
| Non-technical users | Quick task automation | Uses guided commands for common workflows |
| Developers | Faster prototyping | Converts high-level intent into editable starter code |

## How VibeLang Differs From Traditional Languages
Traditional programming languages require exact syntax from the first line. VibeLang starts from intent, then produces code.

| Topic | Traditional Language | VibeLang |
|---|---|---|
| Input style | Syntax-first (for example, `for` loops and function signatures) | Natural-language-first |
| Learning curve | Steeper at start | Gentler entry point |
| Error correction | Compiler/runtime errors in code terms | Clarifying prompts plus code-level feedback |
| User workflow | Write code first, run later | Describe goal, review generated code, run safely |

## Example: Plain English to Python
### User Input (Plain English)
"Read a CSV file called sales.csv, calculate total sales per region, and save the result to totals.csv."

### Possible Generated Python
```python
import pandas as pd

sales = pd.read_csv("sales.csv")
totals = sales.groupby("region", as_index=False)["amount"].sum()
totals.to_csv("totals.csv", index=False)
print("Saved totals.csv")
```

### Why This Helps Beginners
The user starts with plain intent, then sees concrete Python they can run, inspect, and gradually learn.

## Step-by-Step Plain-English Flow
1. Write your goal in simple English.
2. VibeLang sends your instruction to the Ollama interpreter.
3. VibeLang converts the interpreted intent into a structured plan.
4. VibeLang generates Python code and shows it to you.
5. You approve the plan, then VibeLang runs it in a safe sandbox.

## Pseudocode-Style View (Conceptual)
```text
INPUT: "Sort sales.csv by amount descending and save as sorted.csv"

STEP 1: Parse instruction with Ollama
STEP 2: Extract intent = {read_csv, sort_rows, write_csv}
STEP 3: Build intermediate plan
STEP 4: Generate Python from plan
STEP 5: Show code and ask for approval
STEP 6: Execute in sandbox
STEP 7: Return output + explanation
```

## Simple User Experience
1. User enters a plain-English instruction.
2. VibeLang extracts intent (actions, data, outputs, constraints).
3. System generates structured Python code and a short explanation.
4. User reviews the plan and code before execution.
5. Code runs in a safe sandbox with limits.
6. User gets outputs, logs, and suggested improvements.

## What VibeLang Is Not
VibeLang is not:
- A fully autonomous AI engineer.
- Guaranteed to always infer perfect intent.
- A replacement for software engineering fundamentals.
- Safe to run without sandboxing and review.

VibeLang should be presented as **assistive and educational**, not magical.

## Realistic Limitations
- Natural language can be ambiguous.
- Generated code quality depends on instruction clarity.
- External systems (APIs, files, permissions) can still fail.
- Safety filtering may block some requests that look risky.
- Complex enterprise workflows still need human engineering judgment.

## Possible Use Cases
- Rename and organize files using human-readable rules.
- Summarize spreadsheet data into charts and reports.
- Generate email drafts from structured data.
- Build simple classroom exercises that show intent-to-code mapping.
- Prototype scripts for web API data collection.

## Summary
VibeLang is a practical bridge between human instructions and real programming. It lowers entry barriers while still exposing generated Python, so users can automate tasks and learn progressively instead of relying on black-box behavior.