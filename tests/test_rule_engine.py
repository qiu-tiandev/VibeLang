from vibelang.models import NormalizedInstruction
from vibelang.interpreter.rule_engine import extract_rule_intent


def test_rule_engine_extracts_group_sum_flow() -> None:
    n = NormalizedInstruction(
        raw_text="Read sales.csv, calculate total per region, and save totals.csv",
        normalized_text="Read sales.csv, calculate total per region, and save totals.csv",
        lower_text="read sales.csv, calculate total per region, and save totals.csv",
        context={},
    )
    intent = extract_rule_intent(n)
    assert intent.actions == ["read_csv", "group_sum", "write_csv"]
    assert intent.inputs["path"] == "sales.csv"
    assert intent.outputs["path"] == "totals.csv"


def test_rule_engine_extracts_print_range_flow() -> None:
    n = NormalizedInstruction(
        raw_text="loop from 1 to 10\nprint the number",
        normalized_text="loop from 1 to 10 print the number",
        lower_text="loop from 1 to 10 print the number",
        context={},
    )
    intent = extract_rule_intent(n)
    assert intent.actions == ["print_range"]
    assert intent.transforms["start"] == 1
    assert intent.transforms["end"] == 10
