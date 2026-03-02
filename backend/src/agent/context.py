"""Agent context and conversation history manager."""
from __future__ import annotations

from typing import Any


class AgentContext:
    """Manages conversation history and context for the agent."""

    def __init__(self, working_directory: str):
        self.working_directory = working_directory
        self.messages: list[dict[str, Any]] = []
        self.steps: list[dict[str, Any]] = []
        self.step_counter: int = 0
        self.files_modified: list[str] = []

    def add_user_message(self, content: str) -> None:
        self.messages.append({"role": "user", "content": content})

    def add_assistant_message(self, content: str) -> None:
        self.messages.append({"role": "assistant", "content": content})

    def add_tool_call(self, tool_name: str, arguments: dict[str, Any], raw_parts: Any = None) -> None:
        self.messages.append({
            "role": "tool_call",
            "tool_name": tool_name,
            "arguments": arguments,
            "raw_parts": raw_parts,  # Preserved Gemini parts with thought_signature
        })

    def add_tool_result(self, tool_name: str, result: str) -> None:
        self.messages.append({
            "role": "tool_result",
            "tool_name": tool_name,
            "content": result,
        })

    def add_step(self, description: str, tool_name: str | None = None) -> dict[str, Any]:
        self.step_counter += 1
        step = {
            "step_number": self.step_counter,
            "description": description,
            "status": "running",
            "tool_name": tool_name,
        }
        self.steps.append(step)
        return step

    def complete_step(self, step_number: int, status: str = "done") -> None:
        for step in self.steps:
            if step["step_number"] == step_number:
                step["status"] = status
                break

    def track_file_change(self, filepath: str) -> None:
        if filepath not in self.files_modified:
            self.files_modified.append(filepath)

    def get_messages(self) -> list[dict[str, Any]]:
        return self.messages.copy()

    def clear(self) -> None:
        self.messages.clear()
        self.steps.clear()
        self.step_counter = 0
        self.files_modified.clear()
