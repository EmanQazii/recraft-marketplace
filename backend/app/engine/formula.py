"""Part-dimension formulas (E8).

Grammar: numbers, parameter names, + - * /, parentheses and unary minus. The text is parsed
with Python's ast module and every node is checked against a whitelist, so calls, attributes,
subscripts, comparisons and names that are not parameters are rejected before anything runs.
At most 120 characters. A result is rounded to integer mm and must be above 0.
"""

import ast
import operator
from collections.abc import Mapping
from dataclasses import dataclass

MAX_LENGTH = 120

_BINARY = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv}


class FormulaError(ValueError):
    """The formula is not allowed, or it cannot be evaluated with these parameters."""


@dataclass(frozen=True)
class Formula:
    text: str
    names: frozenset[str]
    _tree: ast.Expression

    def evaluate(self, params: Mapping[str, float]) -> float:
        return _eval(self._tree.body, params)

    def evaluate_mm(self, params: Mapping[str, float]) -> int:
        """Rounded to integer mm (half away from zero); must be above 0."""
        value = self.evaluate(params)
        mm = int(value + 0.5) if value >= 0 else -int(-value + 0.5)
        if mm <= 0:
            raise FormulaError(f"{self.text!r} gives {mm} mm; a part dimension must be above 0")
        return mm


def compile_formula(text: str | int | float, allowed_names: set[str] | frozenset[str]) -> Formula:
    """Parse and check a formula. allowed_names are the template's parameter keys."""
    text = str(text).strip()
    if not text:
        raise FormulaError("Formula is empty")
    if len(text) > MAX_LENGTH:
        raise FormulaError(f"Formula is longer than {MAX_LENGTH} characters")
    try:
        tree = ast.parse(text, mode="eval")
    except SyntaxError as exc:
        raise FormulaError(f"{text!r} is not a valid formula") from exc
    names: set[str] = set()
    for node in ast.walk(tree):
        _check(node, text, allowed_names, names)
    return Formula(text=text, names=frozenset(names), _tree=tree)


def _check(node: ast.AST, text: str, allowed: set[str] | frozenset[str], names: set[str]) -> None:
    if isinstance(node, ast.Expression | ast.Load) or type(node) in _BINARY:
        return
    if isinstance(node, ast.BinOp):
        if type(node.op) not in _BINARY:
            raise FormulaError(f"{text!r}: only + - * / are allowed")
        return
    if isinstance(node, ast.UnaryOp):
        if not isinstance(node.op, ast.USub | ast.UAdd):
            raise FormulaError(f"{text!r}: only unary minus is allowed")
        return
    if isinstance(node, ast.USub | ast.UAdd):
        return
    if isinstance(node, ast.Constant):
        if isinstance(node.value, bool) or not isinstance(node.value, int | float):
            raise FormulaError(f"{text!r}: only numbers are allowed as constants")
        return
    if isinstance(node, ast.Name):
        if node.id not in allowed:
            raise FormulaError(f"{text!r}: {node.id!r} is not a parameter of this template")
        names.add(node.id)
        return
    raise FormulaError(f"{text!r}: {type(node).__name__} is not allowed in a formula")


def _eval(node: ast.AST, params: Mapping[str, float]) -> float:
    if isinstance(node, ast.Constant):
        return float(node.value)
    if isinstance(node, ast.Name):
        try:
            return float(params[node.id])
        except KeyError as exc:
            raise FormulaError(f"Parameter {node.id!r} has no value") from exc
    if isinstance(node, ast.UnaryOp):
        v = _eval(node.operand, params)
        return -v if isinstance(node.op, ast.USub) else v
    if isinstance(node, ast.BinOp):
        left, right = _eval(node.left, params), _eval(node.right, params)
        if isinstance(node.op, ast.Div) and right == 0:
            raise FormulaError("Division by zero")
        return _BINARY[type(node.op)](left, right)
    raise FormulaError(f"{type(node).__name__} is not allowed in a formula")  # unreachable after _check
