from vibelang.codegen import generate_python_from_ir
from vibelang.models import IRStep, IntermediateRepresentation


def test_generate_word_count_script() -> None:
    ir = IntermediateRepresentation(
        task="word_count_report",
        steps=[
            IRStep(op="list_files", args={"folder": "notes", "pattern": "*.txt"}),
            IRStep(op="count_words", args={}),
            IRStep(op="write_csv", args={"path": "summary.csv"}),
        ],
        outputs=[{"file": "summary.csv"}],
    )
    code, explanation = generate_python_from_ir(ir)
    assert "Path('notes').glob('*.txt')" in code
    assert "summary.csv" in code
    assert "summary" in explanation.lower()


def test_generate_print_range_script() -> None:
    ir = IntermediateRepresentation(
        task="print_range",
        steps=[IRStep(op="print_range", args={"start": 1, "end": 3})],
        outputs=[],
    )
    code, explanation = generate_python_from_ir(ir)
    assert "for i in range(1, 4):" in code
    assert "print(i)" in code
    assert "range" in explanation.lower()
