import ast
import math
import operator
from pathlib import Path
from typing import Any

from tools.registry import ToolError, ToolRegistry

_BINARY_OPERATORS: dict[type[ast.operator], Any] = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
}
_UNARY_OPERATORS: dict[type[ast.unaryop], Any] = {
    ast.UAdd: operator.pos,
    ast.USub: operator.neg,
}
MAX_FILE_BYTES = 1_000_000
MAX_EXPRESSION_CHARS = 1_000
MAX_AST_NODES = 100
MAX_POWER = 100


def calculate(expression: str) -> int | float:
    if not isinstance(expression, str) or len(expression) > MAX_EXPRESSION_CHARS:
        raise ToolError("Arithmetic expression is invalid or too long.")
    try:
        tree = ast.parse(expression, mode="eval")
    except (SyntaxError, ValueError, RecursionError) as exc:
        raise ToolError("Invalid arithmetic expression.") from exc
    if sum(1 for _ in ast.walk(tree)) > MAX_AST_NODES:
        raise ToolError("Arithmetic expression is too complex.")
    try:
        return _evaluate(tree.body)
    except RecursionError as exc:
        raise ToolError("Arithmetic expression is too complex.") from exc


def _evaluate(node: ast.expr) -> int | float:
    if isinstance(node, ast.Constant) and type(node.value) in (int, float):
        if abs(node.value) > 10**100 or (
            isinstance(node.value, float) and not math.isfinite(node.value)
        ):
            raise ToolError("Arithmetic value is too large.")
        return node.value
    if isinstance(node, ast.BinOp) and type(node.op) in _BINARY_OPERATORS:
        left, right = _evaluate(node.left), _evaluate(node.right)
        if isinstance(node.op, ast.Pow) and abs(right) > MAX_POWER:
            raise ToolError("Exponent is too large.")
        try:
            result = _BINARY_OPERATORS[type(node.op)](left, right)
        except (ArithmeticError, OverflowError) as exc:
            raise ToolError("Arithmetic operation is undefined.") from exc
        if isinstance(result, (int, float)) and abs(result) > 10**100:
            raise ToolError("Arithmetic result is too large.")
        return result
    if isinstance(node, ast.UnaryOp) and type(node.op) in _UNARY_OPERATORS:
        return _UNARY_OPERATORS[type(node.op)](_evaluate(node.operand))
    raise ToolError("Only basic arithmetic expressions are supported.")


def create_builtin_tools(workspace: Path) -> ToolRegistry:
    root = workspace.resolve()
    registry = ToolRegistry()

    def working_directory() -> dict[str, str]:
        return {"path": str(root)}

    def list_directory(path: str = ".") -> list[str]:
        target = _workspace_path(root, path)
        if not target.is_dir():
            raise ToolError("The requested path is not a directory.")
        return sorted(item.name for item in target.iterdir())

    def read_file(path: str) -> str:
        target = _workspace_path(root, path)
        if not target.is_file():
            raise ToolError("The requested path is not a file.")
        if target.stat().st_size > MAX_FILE_BYTES:
            raise ToolError(f"Files larger than {MAX_FILE_BYTES} bytes cannot be read.")
        try:
            return target.read_text(encoding="utf-8")
        except UnicodeDecodeError as exc:
            raise ToolError("Only UTF-8 text files can be read.") from exc

    registry.register("calculator", "Evaluate a basic arithmetic expression.", calculate)
    registry.register("working_directory", "Get the configured workspace path.", working_directory)
    registry.register("list_directory", "List names in a directory inside the workspace.", list_directory)
    registry.register("read_file", "Read a UTF-8 text file inside the workspace.", read_file)
    return registry


def _workspace_path(root: Path, path: str) -> Path:
    target = (root / path).resolve()
    if not target.is_relative_to(root):
        raise ToolError("File access is restricted to the configured workspace.")
    return target
