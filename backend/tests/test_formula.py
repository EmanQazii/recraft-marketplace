"""Formula grammar (E8): whitelist parsing, evaluation and rounding."""

import pytest

from app.engine.formula import MAX_LENGTH, FormulaError, compile_formula

P = {"W", "D", "H"}


VALID = [
    ("W", {"W": 800}, 800),
    ("W - 40", {"W": 800}, 760),
    ("(W - 2 * 18) / 2", {"W": 600}, 282),
    ("-D + 2 * W", {"W": 300, "D": 100}, 500),
    ("W / 3", {"W": 1000}, 333),
    ("W / 8", {"W": 1004}, 126),  # 125.5 rounds half away from zero
    ("250", {}, 250),
    (300, {}, 300),
    ("H*0.5+ 12.5", {"H": 451}, 238),
    ("W - 2 * 18", {"W": 600}, 564),
    ("(W - 40) / 2", {"W": 1000}, 480),
    ("--W", {"W": 50}, 50),
    ("+W - 0.4", {"W": 100}, 100),  # 99.6 rounds to 100
    ("W * D / 1000", {"W": 800, "D": 250}, 200),
    ("(H - 18) * 2 + (W - 36)", {"H": 400, "W": 500}, 1228),
    ("3 * D + 10", {"D": 150}, 460),
    ("W / 2 - (D - 100) / 4", {"W": 800, "D": 300}, 350),
    ("1e3 - W", {"W": 400}, 600),
    ("((W))", {"W": 77}, 77),
    ("W - D - H", {"W": 1000, "D": 200, "H": 300}, 500),
]


@pytest.mark.parametrize(("text", "params", "mm"), VALID)
def test_valid_formulas(text, params, mm):
    assert compile_formula(text, P).evaluate_mm(params) == mm


def test_names_are_collected():
    assert compile_formula("W + D - 10", P).names == {"W", "D"}


@pytest.mark.parametrize("text", [
    "__import__('os')", "abs(W)", "W.real", "W ** 2", "W // 2", "W % 2", "W if D else H", "W > D",
    "[W]", "W[0]", "lambda: 1", "'800'", "True", "X + 1", "W and D", "~W", "", "   ", "W +",
    "W" + " + 1" * 40,
])
def test_rejected_formulas(text):
    with pytest.raises(FormulaError):
        compile_formula(text, P)


@pytest.mark.parametrize("text", [
    "import os", "W; import os", "W;", "W; D", "W\nimport os", "__import__('os').system('ls')",
    "exec('1')", "eval('W')", "open('x')", "W.__class__", "().__class__.__bases__", "globals()", "W := 1",
])
def test_t11_import_and_semicolon_are_rejected_at_validation(text):
    """T11: anything beyond one arithmetic expression is rejected before evaluation."""
    with pytest.raises(FormulaError):
        compile_formula(text, P)


def test_twenty_valid_formulas():
    """Exit check for 3.1: 20 valid formulas evaluate correctly (the parametrised cases above)."""
    assert len(VALID) >= 20


def test_length_limit_is_120():
    ok = "W" + "+1" * ((MAX_LENGTH - 1) // 2)
    assert len(ok) <= MAX_LENGTH
    compile_formula(ok, P)
    with pytest.raises(FormulaError, match="120"):
        compile_formula(ok + "+1", P)


@pytest.mark.parametrize(("text", "params"), [("W - 800", {"W": 800}), ("W - 900", {"W": 800}),
                                              ("W / 10000", {"W": 4})])
def test_result_must_be_above_zero(text, params):
    with pytest.raises(FormulaError, match="above 0"):
        compile_formula(text, P).evaluate_mm(params)


def test_division_by_zero_and_missing_parameter():
    with pytest.raises(FormulaError, match="zero"):
        compile_formula("W / (D - D)", P).evaluate_mm({"W": 1, "D": 2})
    with pytest.raises(FormulaError, match="no value"):
        compile_formula("W + D", P).evaluate_mm({"W": 1})
