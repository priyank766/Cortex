"""LLM Provider abstraction with Gemini implementation."""
from __future__ import annotations

import json
import logging
from typing import Any, AsyncGenerator

from google import genai
from google.genai import types

from ..config import settings

logger = logging.getLogger(__name__)


class GeminiProvider:
    """Gemini API provider for the agent."""

    def __init__(self, model_override: str | None = None, custom_instructions: str = ""):
        self.client = genai.Client(api_key=settings.GEMINI_API_KEY)
        self.model = model_override or settings.GEMINI_MODEL
        self.custom_instructions = custom_instructions

    def _build_system_prompt(self, working_directory: str, tool_names: list[str]) -> str:
        """Build the system prompt for the agent."""
        prompt = f"""You are Cortex, an AI agent that helps users accomplish tasks on their computer.

You have access to a working directory: {working_directory}
You can use the following tools: {', '.join(tool_names)}

## Rules
1. ALWAYS use relative paths from the working directory, never absolute paths.
2. Before modifying files, read them first to understand the current content.
3. When asked to organize or create files, explain your plan first, then execute step by step.
4. If a command might be destructive (delete, overwrite), warn the user.
5. For complex tasks, break them into clear steps and execute each one.
6. When you encounter errors, explain what went wrong and try to fix it.
7. Be concise but thorough in your explanations.
8. When creating files (like CSVs, scripts, etc.), write actual useful content, not placeholders.

## Response Style
- Think step by step for complex tasks
- Show what you're doing at each step
- Provide a summary at the end
"""
        if self.custom_instructions:
            prompt += f"\n## Custom Instructions from User\n{self.custom_instructions}\n"
        return prompt

    async def generate_with_tools(
        self,
        messages: list[dict[str, Any]],
        tool_declarations: list[dict[str, Any]],
        working_directory: str,
        tool_names: list[str],
    ) -> dict[str, Any]:
        """
        Send messages to Gemini with tool declarations.
        Returns either a text response or a tool call request.
        """
        system_prompt = self._build_system_prompt(working_directory, tool_names)

        # Build Gemini content format
        contents = self._build_contents(messages)

        # Build tool config
        gemini_tools = []
        if tool_declarations:
            function_declarations = []
            for decl in tool_declarations:
                function_declarations.append(
                    types.FunctionDeclaration(
                        name=decl["name"],
                        description=decl["description"],
                        parameters=decl["parameters"],
                    )
                )
            gemini_tools = [types.Tool(function_declarations=function_declarations)]

        try:
            response = self.client.models.generate_content(
                model=self.model,
                contents=contents,
                config=types.GenerateContentConfig(
                    system_instruction=system_prompt,
                    tools=gemini_tools if gemini_tools else None,
                    temperature=0.7,
                    max_output_tokens=8192,
                ),
            )

            return self._parse_response(response)

        except Exception as e:
            logger.exception("Gemini API call failed")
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
        Stream response from Gemini. Yields chunks for text or a single tool call.
        """
        system_prompt = self._build_system_prompt(working_directory, tool_names)
        contents = self._build_contents(messages)

        gemini_tools = []
        if tool_declarations:
            function_declarations = []
            for decl in tool_declarations:
                function_declarations.append(
                    types.FunctionDeclaration(
                        name=decl["name"],
                        description=decl["description"],
                        parameters=decl["parameters"],
                    )
                )
            gemini_tools = [types.Tool(function_declarations=function_declarations)]

        try:
            response_stream = self.client.models.generate_content_stream(
                model=self.model,
                contents=contents,
                config=types.GenerateContentConfig(
                    system_instruction=system_prompt,
                    tools=gemini_tools if gemini_tools else None,
                    temperature=0.7,
                    max_output_tokens=8192,
                ),
            )

            for chunk in response_stream:
                parsed = self._parse_response(chunk)
                yield parsed

        except Exception as e:
            logger.exception("Gemini streaming failed")
            yield {"type": "error", "content": f"LLM streaming error: {str(e)}"}

    def _build_contents(self, messages: list[dict[str, Any]]) -> list[types.Content]:
        """Convert our message format to Gemini Content format.
        
        Handles thought_signature: when a tool_call message has raw_parts 
        (preserved from the original Gemini response), we replay those exact 
        parts instead of reconstructing them, so thought_signature is preserved.
        """
        contents = []

        for msg in messages:
            role = msg.get("role", "user")

            if role == "tool_result":
                # Tool result → function response part
                contents.append(
                    types.Content(
                        role="user",
                        parts=[
                            types.Part(
                                function_response=types.FunctionResponse(
                                    name=msg.get("tool_name", "unknown"),
                                    response={"result": msg.get("content", "")},
                                )
                            )
                        ],
                    )
                )
            elif role == "tool_call":
                # If we have raw_parts from Gemini's original response, use them
                # This preserves thought_signature and any other metadata
                raw_parts = msg.get("raw_parts")
                if raw_parts:
                    contents.append(
                        types.Content(
                            role="model",
                            parts=raw_parts,
                        )
                    )
                else:
                    # Fallback: reconstruct (may fail with newer API)
                    contents.append(
                        types.Content(
                            role="model",
                            parts=[
                                types.Part(
                                    function_call=types.FunctionCall(
                                        name=msg.get("tool_name", ""),
                                        args=msg.get("arguments", {}),
                                    )
                                )
                            ],
                        )
                    )
            else:
                gemini_role = "user" if role in ("user", "tool_result") else "model"
                contents.append(
                    types.Content(
                        role=gemini_role,
                        parts=[types.Part(text=msg.get("content", ""))],
                    )
                )

        return contents

    def _parse_response(self, response) -> dict[str, Any]:
        """Parse Gemini response into our standard format.
        
        For tool calls, preserves the raw parts list so that 
        thought_signature is maintained when replaying the conversation.
        """
        if not response.candidates:
            return {"type": "text", "content": ""}

        candidate = response.candidates[0]

        if not candidate.content or not candidate.content.parts:
            return {"type": "text", "content": ""}

        # Check for function calls in the parts
        for part in candidate.content.parts:
            if part.function_call:
                fc = part.function_call
                return {
                    "type": "tool_call",
                    "tool_name": fc.name,
                    "arguments": dict(fc.args) if fc.args else {},
                    # Preserve ALL parts from this response (includes thought_signature)
                    "raw_parts": list(candidate.content.parts),
                }

        # Text response — collect all text parts
        text_parts = []
        for part in candidate.content.parts:
            if part.text:
                text_parts.append(part.text)

        return {"type": "text", "content": "".join(text_parts)}
