# VibeLang Implementation Plan (MVP)

## Goal
Build a minimum viable VibeLang that takes plain-English instructions, translates them into safe Python code, and executes them in a controlled environment.

In this MVP design, interpretation is done by **Ollama only**.

The MVP should prioritize:
- Beginner usability.
- Safety and transparency.
- Predictable behavior over broad coverage.

## Recommended Tech Stack
| Component | Recommendation | Why It Fits |
|---|---|---|
| Core runtime | Python 3.12+ | Readable, large ecosystem, fast iteration |
| API service | FastAPI | Simple API design, automatic docs |
| Command-line UX | Typer | Beginner-friendly CLI layer |
| Data validation | Pydantic | Strong schemas for IR and requests |
| Interpreter access | Ollama HTTP API client | Local-first interpretation with simple deployment |
| Prompt templating | Jinja2 | Clean reusable interpretation/generation prompts |
| Static checks | Ruff + mypy (optional) | Early quality checks on generated/runtime code |
| Sandboxing | Restricted subprocess + policy wrapper | Practical first safety boundary |
| Testing | pytest | Standard and approachable test framework |

## Environment Configuration (.env)
Use a `.env` file to keep interpreter settings out of code.

```env
OLLAMA_API_KEY=replace_with_your_ollama_api_key
OLLAMA_HOST=http://localhost:11434
OLLAMA_MODEL=llama3.1:8b
```

Required for this plan:
- `OLLAMA_API_KEY` must be present.
- `OLLAMA_HOST` must point to reachable Ollama service.
- `OLLAMA_MODEL` must be available locally (`ollama pull` if needed).

## Suggested Libraries and Tools
### Parsing and Interpretation
- `pydantic`: validate structured intent objects.
- `jsonschema`: enforce strict IR schema.
- `rapidfuzz`: fuzzy matching for command synonyms.
- `spacy` (optional): lightweight NLP features for entity hints.

### Execution and Safety
- `subprocess` with tight limits for isolated script runs.
- `tempfile` for ephemeral execution directories.
- `resource` (Linux) or platform-specific controls for quotas.
- `pathlib` for safe path handling.

### Observability
- `structlog` or standard logging for event traces.
- JSON logs for reproducible debugging.

## Minimal Prototype Design
### Components
1. Input API/CLI
2. Interpreter service (Ollama + rule layer)
3. Intent extractor
4. IR builder/validator
5. Python code generator
6. Sandbox executor
7. Result formatter

### MVP Scope (Intentionally Narrow)
Support 8 to 12 high-value commands:
- read_csv
- filter_rows
- group_sum
- sort_rows
- write_csv
- list_files
- read_text
- count_words
- rename_files
- fetch_json (network opt-in)

Narrow scope makes behavior testable and safer.

## Data Flow Between Components
```text
User Instruction
  -> Input Normalizer
    -> NL Interpreter (Ollama + rules)
  -> Intent Object
  -> IR Builder
  -> IR Validator
  -> Python Generator
  -> Safety Validator
  -> Sandbox Runner
  -> Result + Explanation
```

## Run MVP in 7 Steps
1. Install Python dependencies and start local Ollama service.
2. Create `.env` with `OLLAMA_API_KEY`, `OLLAMA_HOST`, and `OLLAMA_MODEL`.
3. Verify model availability with `ollama list`.
4. Start VibeLang API/CLI.
5. Enter plain-English instruction.
6. Review generated plan and Python code.
7. Approve execution and inspect outputs/logs.

## Step-by-Step Implementation Phases
## Phase 1: Project Setup and Schemas
1. Create FastAPI + Typer project skeleton.
2. Define Pydantic models for input, intent, IR, and execution result.
3. Define operation allowlist and schema rules.

Deliverable: strict typed models and validation pipeline.

## Phase 2: Interpretation Layer (Hybrid)
1. Build prompt template for intent extraction.
2. Add deterministic rule mapper for common verbs and entities.
3. Merge Ollama and rule outputs into a normalized intent object.
4. Add confidence scoring and ambiguity flags.

Deliverable: stable intent extraction with fallback behavior.

Implementation note: use Ollama for the model call and rules for deterministic constraints.

## Phase 3: IR Builder and Validator
1. Convert intent to AST-like IR operations.
2. Validate operation order and required arguments.
3. Reject unsupported or unsafe operation graphs.

Deliverable: reliable intermediate representation.

## Phase 4: Python Code Generator
1. Create template per supported operation.
2. Compose operation templates into full script.
3. Inject imports, runtime checks, and comments.
4. Return code plus human-readable explanation.

Deliverable: deterministic code output for approved IR.

## Phase 5: Sandbox Execution
1. Write generated code to temporary directory.
2. Run with time/memory limits and restricted permissions.
3. Capture stdout, stderr, and output artifacts.
4. Return structured execution result.

Deliverable: safe, observable execution loop.

## Phase 6: User Review and Clarification UX
1. Show interpreted plan before execution.
2. Ask clarifying questions for low-confidence fields.
3. Require confirmation for side-effect actions.

Deliverable: beginner-trust workflow with explicit control.

## Compiler/Interpreter Pipeline Pseudocode
```python
def run_vibelang(user_text: str, context: dict) -> dict:
    normalized = normalize_input(user_text, context)

    # 1) Hybrid interpretation
    ollama_intent = ollama_extract_intent(normalized)
    rule_intent = rules_extract_intent(normalized)
    intent = merge_intents(ollama_intent, rule_intent)

    # 2) Ambiguity gate
    if intent.confidence < 0.75 or intent.missing_required_fields:
        questions = build_clarifying_questions(intent)
        return {"status": "needs_clarification", "questions": questions}

    # 3) Build and validate IR
    ir = build_ir(intent)
    validate_ir_or_raise(ir)

    # 4) Generate code from trusted templates
    py_code = generate_python_from_ir(ir)

    # 5) Validate safety policy
    policy_report = check_safety_policy(ir, py_code)
    if not policy_report.allowed:
        return {"status": "blocked", "reason": policy_report.reason}

    # 6) Execute in sandbox
    result = execute_in_sandbox(py_code, context)

    # 7) Return code and output for learning + transparency
    return {
        "status": result.status,
        "code": py_code,
        "stdout": result.stdout,
        "stderr": result.stderr,
        "artifacts": result.artifacts,
        "explanation": explain_code_and_result(ir, result),
    }
```

## Example Prompt and Rule Design
### Example Intent Prompt (System)
"You are an intent extractor. Return strict JSON with fields: actions, inputs, transforms, outputs, constraints, confidence. Use only allowed actions list. If details are missing, set missing_required_fields."

### Ollama Request Example (Pseudo-HTTP)
```text
POST {OLLAMA_HOST}/api/generate
Authorization: Bearer {OLLAMA_API_KEY}
Body:
{
    "model": "{OLLAMA_MODEL}",
    "prompt": "<intent extraction prompt>",
    "format": "json",
    "stream": false
}
```

### Allowed Actions List (Example)
| Action | Required Args | Description |
|---|---|---|
| read_csv | path | Load CSV data |
| filter_rows | condition | Keep rows matching condition |
| group_sum | group_column, value_column | Aggregate numeric column |
| write_csv | path | Save result as CSV |

### Rule Example
If instruction contains "total per" and a known numeric column, map to `group_sum`.

## Handling Ambiguous or Incomplete Instructions
Use a structured policy:
1. Detect missing entities (file path, column names, output destination).
2. Ask focused multiple-choice or short-form questions.
3. Show default assumptions and allow edit.
4. Never run side effects until ambiguity is resolved.

### Clarification Example
Instruction: "Summarize transactions and save it."

Questions:
- "Which input file should I use?"
- "How should I summarize: by day, category, or merchant?"
- "What output filename do you want?"

## Testing Strategy
### Unit Tests
- Input normalization behavior.
- Intent merge logic.
- IR schema validation.
- Template rendering correctness.

### Golden Tests (NL -> IR -> Code)
Store fixed cases with expected IR and Python output to detect regressions.

### Safety Tests
- Path traversal attempts.
- Prompt injection payloads.
- Excessive loop/resource requests.

### Ollama Integration Tests
- Missing `OLLAMA_API_KEY` should fail fast with clear message.
- Invalid `OLLAMA_API_KEY` should return authentication error path.
- Unreachable `OLLAMA_HOST` should return connection troubleshooting steps.
- Unknown `OLLAMA_MODEL` should return model setup guidance.

### Ambiguity Tests
Confirm system asks questions instead of silently guessing.

### Beginner Usability Tests
Small user sessions to validate:
- Is the plan understandable?
- Is generated code readable?
- Are error messages actionable?

## Extending VibeLang With New Commands
1. Define new command spec (name, args, constraints).
2. Add schema entry in allowed actions registry.
3. Add intent mapping rules and prompt examples.
4. Implement code template for Python generation.
5. Add tests: unit, golden, safety.
6. Document examples in user-facing help.

This extension model keeps growth controlled and avoids free-form drift.

## Realistic Limitations and Safety Considerations
- Ollama interpretation can still misread vague requests.
- Some tasks are too broad for safe automatic generation.
- Sandboxing reduces risk but does not eliminate all security concerns.
- The MVP should default to deny for unknown operations.
- Human review remains required for sensitive or destructive tasks.

## Roadmap for Future Improvements
## Near-Term (v0.2 to v0.4)
1. Better clarification UX with guided forms.
2. Richer operation library for spreadsheet and file workflows.
3. Improved error explanations with suggested fixes.

## Mid-Term (v0.5 to v0.9)
1. Multi-backend code generation adapters (JavaScript and SQL).
2. Policy profiles for classroom vs enterprise environments.
3. Reusable project templates for common automation tasks.

## Long-Term (v1+)
1. Explainability reports showing why each code block was generated.
2. Optional local/offline inference mode.
3. Collaborative history and versioning of instruction-to-code runs.

## Practical First Prototype (2 to 4 Weeks)
- Week 1: schemas, input API/CLI, and intent extraction prompt.
- Week 2: IR builder, template generator, and baseline tests.
- Week 3: sandbox runner, policy validator, and clarification flow.
- Week 4: usability polish, logging, docs, and demo scenarios.

This schedule is realistic for a small team building a constrained, demonstrable MVP.