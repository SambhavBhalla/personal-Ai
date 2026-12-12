from collections.abc import Callable
from typing import Any


class ToolError(ValueError):
    """Raised when tool input is invalid or a tool cannot complete safely."""


class ToolRegistry:
    def __init__(self) -> None:
        self._tools: dict[str, tuple[str, Callable[..., Any]]] = {}

    def register(self, name: str, description: str, handler: Callable[..., Any]) -> None:
        if not name or name in self._tools:
            raise ValueError(f"Tool name is empty or already registered: {name!r}")
        self._tools[name] = (description, handler)

    def list_tools(self) -> list[dict[str, str]]:
        return [
            {"name": name, "description": description}
            for name, (description, _) in self._tools.items()
        ]

    def execute(self, name: str, arguments: dict[str, Any]) -> Any:
        if name not in self._tools:
            raise ToolError(f"Unknown tool: {name}")
        try:
            return self._tools[name][1](**arguments)
        except TypeError as exc:
            raise ToolError("Invalid arguments for tool.") from exc
        except OSError as exc:
            raise ToolError("The requested file operation could not be completed.") from exc
