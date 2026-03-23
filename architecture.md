# VibeLang Architecture

## Purpose
This document explains how VibeLang can convert plain-English instructions into executable code, with Python as the default backend.

For the MVP, VibeLang uses **Ollama only** for the interpretation stage.

The architecture is designed to be:
- Beginner-friendly at the interface level.
- Deterministic enough for predictable behavior.
- Safe by default through sandboxed execution.
- Extensible for additional backend languages.

## System Architecture (High Level)
VibeLang uses a staged pipeline where each stage has one responsibility.

| Layer | Responsibility | Output |
|---|---|---|
| Input Layer | Capture user instruction and context | Normalized instruction object |
| Interpretation Layer | Use Ollama to understand meaning and extract intent | Intent graph |
| Planning Layer | Build structured steps and constraints | IR (intermediate representation) |
| Code Generation Layer | Convert IR to Python code | Python source + explanation |
| Validation Layer | Static checks and policy checks | Approved or rejected plan |
| Execution Layer | Run in sandbox, capture output | Result bundle (stdout, files, errors) |
| Feedback Layer | Explain failures, ask clarifying questions | Revised instruction cycle |

## Text-Based Architecture Diagram
```text
+------------------+
| User Interface   |
| (CLI/Web/IDE)    |
+--------+---------+
         |
         v
+------------------+      +-------------------------+
| Input Normalizer |----->| Safety Pre-Filter       |
| (cleanup/context)|      | (block obvious risks)   |
+--------+---------+      +------------+------------+
         |                               |
         v                               v
+------------------+           +--------------------+
| NL Interpreter   |---------->| Intent Extractor   |
| (Ollama + rules) |           | (entities/actions) |
+--------+---------+           +---------+----------+
         |                               |
         +---------------+---------------+
                         v
                +------------------+
                | IR Builder       |
                | (AST-like plan)  |
                +--------+---------+
                         |
                         v
                +------------------+
                | Code Generator   |
                | (Python default) |
                +--------+---------+
                         |
                         v
                +------------------+
                | Validator        |
                | lint/policy/type |
                +--------+---------+
                         |
            +------------+-------------+
            |                          |
            v                          v
 +-------------------+       +----------------------+
 | Clarification UX  |       | Sandbox Executor     |
 | (if ambiguous)    |       | time/memory/fs limits|
 +-------------------+       +----------+-----------+
                                         |
                                         v
                               +----------------------+
                               | Result Explainer     |
                               | outputs + next steps |
                               +----------------------+
```

## Input Handling and Parsing
### Input Sources
- CLI command prompt.
- Web form or chat-like UI.
- IDE extension panel.

### Normalization
The input layer performs:
- Whitespace cleanup and sentence segmentation.
- Context capture (current directory, optional file list, selected template).
- Safety pre-scan for prohibited operations.

### Beginner-Friendly Parsing
VibeLang should support simple command patterns such as:
- "Read file X, do Y, save Z"
- "Fetch data from URL, filter rows where amount > 100"
- "Loop through files and rename using date"

## Natural Language Interpretation Layer
The interpretation layer combines:
- **Ollama understanding** for flexible natural language.
- **Rule constraints** for predictable mapping of common intents.

This hybrid approach is more feasible than pure free-form generation because it balances flexibility with control.

## Step-by-Step Internal Execution
1. Accept plain-English input and normalize text.
2. Run safety pre-filter for obvious risky intent.
3. Send normalized instruction to Ollama for interpretation.
4. Extract actions, entities, constraints, and expected outputs.
5. Build IR and validate required fields.
6. Generate Python from trusted templates.
7. Validate policy and prompt user if ambiguous.
8. Execute in sandbox and return structured results.

## Pseudocode-Style Internal Pipeline
```text
receive(user_instruction)
normalized = normalize(user_instruction)
if prefilter_blocks(normalized):
  return blocked_reason

ollama_output = ollama_interpret(normalized)
intent = extract_intent(ollama_output)

if intent.confidence < threshold or missing_fields(intent):
  return ask_clarifying_questions(intent)

ir = build_ir(intent)
python_code = generate_python(ir)

if violates_policy(ir, python_code):
  return blocked_reason

result = execute_in_sandbox(python_code)
return format_result(result)
```

## Intent Extraction
Intent extraction identifies:
- Actions: read, filter, calculate, save, send.
- Entities: files, columns, URLs, folder paths.
- Constraints: formats, conditions, limits.
- Output expectations: file, table, printed summary.

### Example Intent Record
| Field | Example Value |
|---|---|
| action_chain | ["read_csv", "group_sum", "write_csv"] |
| inputs | {"file": "sales.csv"} |
| transforms | {"group_by": "region", "sum": "amount"} |
| outputs | {"file": "totals.csv"} |
| confidence | 0.88 |

## Intermediate Representation (IR)
VibeLang uses an AST-like IR to separate intent from language syntax.

### Why IR Matters
- Keeps interpretation and code generation decoupled.
- Allows multiple target backends later.
- Makes validation and safety checks easier.

### Example IR (YAML-like)
```yaml
task: aggregate_sales_by_region
steps:
  - op: read_csv
    args:
      path: sales.csv
  - op: group_by_sum
    args:
      group_column: region
      value_column: amount
  - op: write_csv
    args:
      path: totals.csv
outputs:
  - file: totals.csv
```

## Code Generation Pipeline
1. Map IR nodes to trusted code templates.
2. Fill templates with extracted arguments.
3. Add imports and minimal runtime checks.
4. Emit readable Python code with comments.
5. Attach a plain-language explanation.

### Why Template-Driven Generation
Template-driven code generation reduces unpredictable outputs compared with unrestricted generation and improves testability.

## Execution Model
### Default Model
- Generate Python source.
- Validate source against safety policies.
- Run inside sandboxed Python runtime.
- Capture logs and outputs.
- Return result summary and generated code.

### Safe Execution Principles
- No unrestricted shell access.
- File system access scoped to a workspace allowlist.
- Network access disabled by default.
- CPU time and memory quotas enforced.

## Error Handling and Ambiguity Resolution
When user input is unclear, VibeLang should not guess silently.

### Strategy
1. Compute confidence score from interpretation stage.
2. If below threshold, ask a clarifying question.
3. Show the interpreted plan before execution.
4. Require user confirmation for side effects (write/delete/send).

### Example Clarification
User request: "Clean my data and save it."

System question:
- "Which file should I clean?"
- "How should missing values be handled: remove rows, fill with zero, or fill with median?"
- "Where should I save the output file?"

## Security Model and Sandboxing
| Threat | Mitigation |
|---|---|
| Prompt injection in user text | Strict IR schema and operation allowlist |
| Dangerous file operations | Path restrictions and confirmation gates |
| Infinite loops/heavy jobs | Timeout and resource limits |
| Data exfiltration | Network off by default, explicit opt-in |
| Hidden side effects | Plan preview + explicit consent |

## Optional Multiple Backend Languages
Python is primary because it is readable and has strong automation libraries.

Interpretation remains Ollama-only in the MVP even if code generation later supports multiple target languages.

Optional future backends:
- JavaScript for browser-based execution contexts.
- SQL for pure data-query tasks.
- Bash for controlled local automation (high risk, opt-in only).

The backend adapter pattern can translate shared IR to each target language while reusing interpretation logic.

## End-to-End Flow Example
### User Instruction
"Find all .txt files in notes folder, count words in each file, and create summary.csv with filename and word_count."

### Step 1: Parsed Intent
- action_chain: [list_files, read_text, count_words, write_csv]
- inputs: folder=notes, pattern=*.txt
- outputs: summary.csv

### Step 2: IR
```yaml
task: word_count_report
steps:
  - op: list_files
    args: {folder: notes, pattern: "*.txt"}
  - op: for_each
    body:
      - op: read_text
      - op: count_words
  - op: write_csv
    args: {path: summary.csv, columns: [filename, word_count]}
```

### Step 3: Generated Python (Simplified)
```python
from pathlib import Path
import csv

rows = []
for p in Path("notes").glob("*.txt"):
    text = p.read_text(encoding="utf-8", errors="ignore")
    rows.append({"filename": p.name, "word_count": len(text.split())})

with open("summary.csv", "w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(f, fieldnames=["filename", "word_count"])
    writer.writeheader()
    writer.writerows(rows)

print("Created summary.csv")
```

### Step 4: Execution Result
- Status: success
- Output file: summary.csv
- Rows written: 17
- Notes: no restricted operations detected

## Feasibility Notes
VibeLang is feasible as an MVP today if it uses:
- A narrow command scope.
- A strict IR schema.
- Ollama-only interpretation for predictable deployment.
- Template-based code generation.
- Mandatory sandboxing and user confirmation loops.

It is not realistic to promise perfect interpretation for every free-form request. Reliability should improve incrementally through testing, templates, and user feedback loops.