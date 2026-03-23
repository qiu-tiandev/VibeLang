"""Build user clarification questions for ambiguous requests."""

from __future__ import annotations

from .models import Intent


def build_clarifying_questions(intent: Intent) -> list[str]:
    questions: list[str] = []
    for field in intent.missing_required_fields:
        if field == "actions":
            questions.append("What would you like me to do? Example: read CSV, summarize, save output.")
        elif field.endswith(".path"):
            questions.append("Which file path should I use?")
        elif field.endswith(".group_column"):
            questions.append("Which column should I group by?")
        elif field.endswith(".value_column"):
            questions.append("Which numeric column should I sum?")
        elif field.endswith(".column"):
            questions.append("Which column should I sort by?")
        elif field.endswith(".order"):
            questions.append("Should sorting be ascending or descending?")
        elif field.endswith(".folder"):
            questions.append("Which folder should I read files from?")
        elif field.endswith(".pattern"):
            questions.append("What file pattern should I use? Example: *.txt")
        else:
            questions.append(f"Please provide: {field}")
    return sorted(set(questions))
