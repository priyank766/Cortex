"""Tool base class and registry."""
from __future__ import annotations

import logging
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Callable, Awaitable

logger = logging.getLogger(__name__)


@dataclass
class ToolContext:
    """Context passed to every tool execution."""
    working_directory: str
    allowed_directories: list[str] = field(default_factory=list)
    # Optional callback so tools can emit WebSocket events (e.g. sandbox status)
    event_callback: Callable[[str, dict[str, Any]], Awaitable[None]] | None = None


@dataclass
class ToolResult:
    """Result from a tool execution."""
    output: str
    is_error: bool = False
    metadata: dict[str, Any] = field(default_factory=dict)


class Tool(ABC):
    """Abstract base class for all tools."""

    name: str
    description: str
    parameters: dict[str, Any]  # JSON Schema for function calling
    requires_approval: bool = False

    @abstractmethod
    async def execute(self, arguments: dict[str, Any], context: ToolContext) -> ToolResult:
        """Execute the tool with the given arguments."""
        ...

    def to_function_declaration(self) -> dict[str, Any]:
        """Convert tool to Gemini function declaration format."""
        return {
            "name": self.name,
            "description": self.description,
            "parameters": self.parameters,
        }


class ToolRegistry:
    """Registry for discovering and managing tools."""

    def __init__(self):
        self._tools: dict[str, Tool] = {}

    def register(self, tool: Tool) -> None:
        """Register a tool."""
        logger.info(f"Registering tool: {tool.name}")
        self._tools[tool.name] = tool

    def get(self, name: str) -> Tool | None:
        """Get a tool by name."""
        return self._tools.get(name)

    def list_tools(self) -> list[Tool]:
        """List all registered tools."""
        return list(self._tools.values())

    def get_function_declarations(self) -> list[dict[str, Any]]:
        """Get all tool declarations for the LLM."""
        return [tool.to_function_declaration() for tool in self._tools.values()]

    def requires_approval(self, tool_name: str) -> bool:
        """Check if a tool requires user approval."""
        tool = self._tools.get(tool_name)
        return tool.requires_approval if tool else True  # Default to requiring approval
