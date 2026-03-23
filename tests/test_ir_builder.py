from vibelang.ir_builder import build_ir
from vibelang.models import Intent


def test_build_ir_from_intent() -> None:
    intent = Intent(
        actions=["read_csv", "group_sum", "write_csv"],
        inputs={"path": "sales.csv"},
        transforms={"group_column": "region", "value_column": "amount"},
        outputs={"path": "totals.csv"},
        confidence=0.9,
    )
    ir = build_ir(intent)
    assert ir.task == "read_csv_group_sum_write_csv"
    assert ir.steps[-1].args["path"] == "totals.csv"
