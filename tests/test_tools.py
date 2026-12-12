import pytest

from tools.builtin import calculate, create_builtin_tools
from tools.registry import ToolError


def test_calculator_supports_basic_arithmetic_without_python_execution():
    assert calculate("(2 + 3) * -4 / 2") == -10
    with pytest.raises(ToolError):
        calculate("__import__('os').getcwd()")
    with pytest.raises(ToolError):
        calculate("2 ** 101")
    with pytest.raises(ToolError):
        calculate(2)
    with pytest.raises(ToolError):
        calculate("1" * 1_001)


def test_read_file_is_limited_to_workspace(tmp_path):
    inside = tmp_path / "note.txt"
    inside.write_text("hello", encoding="utf-8")
    outside = tmp_path.parent / "outside.txt"
    outside.write_text("secret", encoding="utf-8")
    tools = create_builtin_tools(tmp_path)

    assert tools.execute("read_file", {"path": "note.txt"}) == "hello"
    with pytest.raises(ToolError):
        tools.execute("read_file", {"path": "../outside.txt"})


def test_registry_rejects_duplicate_and_unknown_tools():
    from tools.registry import ToolRegistry

    registry = ToolRegistry()
    registry.register("sample", "A test tool.", lambda: "ok")
    with pytest.raises(ValueError):
        registry.register("sample", "Duplicate.", lambda: "no")
    with pytest.raises(ToolError):
        registry.execute("missing", {})
