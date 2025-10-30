"""Expression evaluation utilities for the Telegram calculator bot."""
from __future__ import annotations

import ast
from decimal import Decimal, DivisionByZero, InvalidOperation, getcontext
from typing import Callable, Dict, Type

__all__ = [
    "CalculatorError",
    "calculate",
    "evaluate_expression",
]

# Set a reasonable precision for decimal operations.
getcontext().prec = 28


class CalculatorError(ValueError):
    """Raised when the calculator cannot evaluate an expression."""


_BIN_OPS: Dict[Type[ast.operator], Callable[[Decimal, Decimal], Decimal]] = {
    ast.Add: lambda a, b: a + b,
    ast.Sub: lambda a, b: a - b,
    ast.Mult: lambda a, b: a * b,
    ast.Div: lambda a, b: a / b,
    ast.FloorDiv: lambda a, b: a // b,
    ast.Mod: lambda a, b: a % b,
}


def _power(a: Decimal, b: Decimal) -> Decimal:
    if b != b.to_integral_value():
        raise CalculatorError("The exponent must be an integer.")
    exponent = int(b)
    try:
        return a.__pow__(exponent)
    except (InvalidOperation, DivisionByZero) as exc:
        raise CalculatorError("Invalid exponentiation operation.") from exc


_BIN_OPS[ast.Pow] = _power

_UNARY_OPS: Dict[Type[ast.unaryop], Callable[[Decimal], Decimal]] = {
    ast.UAdd: lambda a: a,
    ast.USub: lambda a: -a,
}


def _to_decimal(value: int | float | Decimal) -> Decimal:
    if isinstance(value, Decimal):
        return value
    if isinstance(value, bool):  # bool is a subclass of int but must be rejected
        raise CalculatorError("Boolean values are not supported.")
    try:
        return Decimal(str(value))
    except (InvalidOperation, ValueError) as exc:
        raise CalculatorError("Unsupported numeric literal.") from exc


class _ExpressionEvaluator(ast.NodeVisitor):
    """Safely evaluate arithmetic expressions built from Decimal numbers."""

    def visit(self, node: ast.AST) -> Decimal:  # type: ignore[override]
        return super().visit(node)

    def visit_Expression(self, node: ast.Expression) -> Decimal:  # noqa: N802
        return self.visit(node.body)

    def visit_BinOp(self, node: ast.BinOp) -> Decimal:  # noqa: N802
        op_type = type(node.op)
        if op_type not in _BIN_OPS:
            raise CalculatorError("Unsupported binary operator.")
        left = self.visit(node.left)
        right = self.visit(node.right)
        try:
            return _BIN_OPS[op_type](left, right)
        except DivisionByZero as exc:
            raise CalculatorError("Division by zero is not allowed.") from exc
        except InvalidOperation as exc:
            raise CalculatorError("Invalid arithmetic operation.") from exc

    def visit_UnaryOp(self, node: ast.UnaryOp) -> Decimal:  # noqa: N802
        op_type = type(node.op)
        if op_type not in _UNARY_OPS:
            raise CalculatorError("Unsupported unary operator.")
        operand = self.visit(node.operand)
        return _UNARY_OPS[op_type](operand)

    def visit_Constant(self, node: ast.Constant) -> Decimal:  # noqa: N802
        if isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
            return _to_decimal(node.value)
        raise CalculatorError("Only numeric literals are supported.")

    def visit_Num(self, node: ast.Num) -> Decimal:  # type: ignore[override]  # pragma: no cover
        return _to_decimal(node.n)

    def generic_visit(self, node: ast.AST) -> Decimal:  # type: ignore[override]
        raise CalculatorError("Unsupported expression component.")


def evaluate_expression(expression: str) -> Decimal:
    """Evaluate an arithmetic expression and return the result as a Decimal."""
    if expression is None:
        raise CalculatorError("Expression cannot be None.")

    cleaned = expression.strip()
    if not cleaned:
        raise CalculatorError("Expression cannot be empty.")

    try:
        tree = ast.parse(cleaned, mode="eval")
    except SyntaxError as exc:
        raise CalculatorError("Invalid expression syntax.") from exc

    evaluator = _ExpressionEvaluator()
    return evaluator.visit(tree)


def _format_decimal(value: Decimal) -> str:
    value = +value  # Apply current context (rounding, etc.)
    as_string = format(value, "f")
    if "." in as_string:
        as_string = as_string.rstrip("0").rstrip(".")
    if as_string in {"", "-0"}:
        return "0"
    return as_string


def calculate(expression: str) -> str:
    """Evaluate *expression* and return the result formatted as a string."""
    result = evaluate_expression(expression)
    return _format_decimal(result)
