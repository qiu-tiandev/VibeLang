from vibelang.normalizer import normalize_input, strip_vl_comments


def test_normalize_input_collapses_whitespace() -> None:
    n = normalize_input("  Read   sales.csv   and save  ")
    assert n.normalized_text == "Read sales.csv and save"
    assert n.lower_text == "read sales.csv and save"


def test_strip_vl_comments_removes_full_and_inline_comments() -> None:
    src = """// top-level comment
loop from 1 to 3 // print a few numbers
print the number
"""
    assert strip_vl_comments(src) == "loop from 1 to 3\nprint the number"


def test_strip_vl_comments_preserves_non_comment_double_slash() -> None:
    src = "fetch from https://example.com/data"
    assert strip_vl_comments(src) == "fetch from https://example.com/data"
