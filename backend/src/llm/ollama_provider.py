"""LLM Provider abstraction with Ollama implementation."""
from __future__ import annotations

import json
import logging
from typing import Any, AsyncGenerator

import ollama

from ..config import settings
from .prompt import build_system_prompt

logger = logging.getLogger(__name__)


class OllamaProvider:
    """Ollama API provider for the agent."""

    def __init__(self, model_override: str | None = None, custom_instructions: str = ""):
        self.client = ollama.AsyncClient(host=settings.OLLAMA_BASE_URL)
        self.model = model_override or settings.OLLAMA_MODEL
        self.custom_instructions = custom_instructions

    async def generate_with_tools(
        self,
        messages: list[dict[str, Any]],
        tool_declarations: list[dict[str, Any]],
        working_directory: str,
        tool_names: list[str],
    ) -> dict[str, Any]:
        """
        Send messages to Ollama with tool declarations.
        Returns either a text response or a tool call request.
        """
        system_prompt = build_system_prompt(working_directory, tool_names, self.custom_instructions)

        # Build Ollama messages format
        ollama_messages = [{"role": "system", "content": system_prompt}]
        for msg in messages:
            role = msg.get("role", "user")

            if role == "tool_result":
                ollama_messages.append({
                    "role": "tool",
                    "content": msg.get("content", ""),
                })
            elif role == "tool_call":
                ollama_messages.append({
                    "role": "assistant",
                    "tool_calls": [{
                        "function": {
                            "name": msg.get("tool_name", ""),
                            "arguments": msg.get("arguments", {})
                        }
                    }]
                })
            else:
                ollama_messages.append({
                    "role": role,
                    "content": msg.get("content", "")
                })

        # Build tool config
        ollama_tools = []
        if tool_declarations:
            for decl in tool_declarations:
                ollama_tools.append({
                    "type": "function",
                    "function": {
                        "name": decl["name"],
                        "description": decl["description"],
                        "parameters": decl["parameters"]
                    }
                })

        try:
            response = await self.client.chat(
                model=self.model,
                messages=ollama_messages,
                tools=ollama_tools if ollama_tools else None,
                options={"temperature": 0.7}
            )

            return self._parse_response(response)

        except Exception as e:
            logger.exception("Ollama API call failed")
            return {
                "type": "error",
                "content": f"LLM API error: {str(e)}",
            }

    async def generate_stream(
        self,
        messages: list[dict[str, Any]],
        tool_declarations: list[dict[str, Any]],
        working_directory: str,
        tool_names: list[str],
    ) -> AsyncGenerator[dict[str, Any], None]:
        """
        Stream response from Ollama.
        """
        # For simplicity, we just yield the final result.
        # Ollama's python client supports streaming, but handling tool calls via stream can be complex.
        result = await self.generate_with_tools(messages, tool_declarations, working_directory, tool_names)
        yield result

    def _parse_response(self, response: dict[str, Any]) -> dict[str, Any]:
        """Parse Ollama response into our standard format."""
        message = response.get("message", {})
        
        if message.get("tool_calls"):
            tool_call = message["tool_calls"][0]
            function = tool_call.get("function", {})
            return {
                "type": "tool_call",
                "tool_name": function.get("name", ""),
                "arguments": function.get("arguments", {}),
            }
        else:
            return {
                "type": "text",
                "content": message.get("content", ""),
            }
