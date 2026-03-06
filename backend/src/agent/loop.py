"""Core agent loop — ReAct pattern: Reason → Act → Observe → Repeat."""
from __future__ import annotations

import asyncio
import json
import logging
from typing import Any, Callable, Awaitable

from ..config import settings
from ..llm.provider import GeminiProvider
from ..tools.base import ToolRegistry, ToolContext, ToolResult
from .context import AgentContext

logger = logging.getLogger(__name__)

# Type for the callback that sends WebSocket events
EventCallback = Callable[[str, dict[str, Any]], Awaitable[None]]


class AgentLoop:
    """
    Core agent loop using the ReAct pattern.

    Flow:
    1. Send user message + history + tools to LLM
    2. If LLM returns tool_call → check approval → execute → feed result back → repeat
    3. If LLM returns text → stream to user → done
    4. If max iterations reached → stop with warning
    """

    def __init__(
        self,
        llm: GeminiProvider,
        tool_registry: ToolRegistry,
        context: AgentContext,
        save_message_callback: Callable | None = None,
        auto_approve: bool = False,
        max_iterations: int | None = None,
    ):
        self.llm = llm
        self.tool_registry = tool_registry
        self.context = context
        self.max_iterations = max_iterations or settings.MAX_AGENT_ITERATIONS
        self._cancelled = False
        self._pending_approval: asyncio.Future | None = None
        self._save_msg = save_message_callback
        self._auto_approve = auto_approve

    def cancel(self) -> None:
        """Cancel the current agent loop."""
        self._cancelled = True
        if self._pending_approval and not self._pending_approval.done():
            self._pending_approval.cancel()

    async def run(self, user_message: str, send_event: EventCallback) -> None:
        """
        Run the agent loop for a user message.

        Args:
            user_message: The user's input message
            send_event: Callback to send WebSocket events to the frontend
        """
        self._cancelled = False
        self.context.add_user_message(user_message)

        # Send thinking indicator
        await send_event("thinking", {"content": "Processing your request..."})

        iteration = 0

        while iteration < self.max_iterations and not self._cancelled:
            iteration += 1
            logger.info(f"Agent loop iteration {iteration}/{self.max_iterations}")

            # Get LLM response with tools
            tool_declarations = self.tool_registry.get_function_declarations()
            tool_names = [t.name for t in self.tool_registry.list_tools()]

            response = await self.llm.generate_with_tools(
                messages=self.context.get_messages(),
                tool_declarations=tool_declarations,
                working_directory=self.context.working_directory,
                tool_names=tool_names,
            )

            if self._cancelled:
                await send_event("assistant_done", {"content": "Cancelled."})
                return

            response_type = response.get("type", "text")

            # ──── Text response → stream to user and finish ────
            if response_type == "text":
                content = response.get("content", "")
                if content:
                    self.context.add_assistant_message(content)
                    if self._save_msg:
                        await self._save_msg("assistant", content)
                    await send_event("assistant_chunk", {"content": content})
                await send_event("assistant_done", {})
                return

            # ──── Error → report and finish ────
            elif response_type == "error":
                error_msg = response.get("content", "Unknown error")
                await send_event("error", {"content": error_msg})
                return

            # ──── Tool call → execute tool ────
            elif response_type == "tool_call":
                tool_name = response.get("tool_name", "")
                arguments = response.get("arguments", {})
                raw_parts = response.get("raw_parts")

                logger.info(f"Tool call: {tool_name}({json.dumps(arguments, default=str)[:200]})")

                # Record tool call in context (with raw_parts for thought_signature)
                self.context.add_tool_call(tool_name, arguments, raw_parts=raw_parts)
                if self._save_msg:
                    await self._save_msg("tool_call", "", tool_name, arguments)

                # Add step for progress tracking
                step = self.context.add_step(
                    description=f"Running {tool_name}",
                    tool_name=tool_name,
                )

                # Notify frontend about tool call
                await send_event("tool_call", {
                    "tool_name": tool_name,
                    "arguments": arguments,
                    "step": step,
                })

                # Check if tool exists
                tool = self.tool_registry.get(tool_name)
                if not tool:
                    error = f"Unknown tool: {tool_name}"
                    self.context.add_tool_result(tool_name, error)
                    self.context.complete_step(step["step_number"], "failed")
                    await send_event("tool_result", {
                        "tool_name": tool_name,
                        "result": error,
                        "is_error": True,
                        "step": step,
                    })
                    continue

                # Check if approval is needed
                if tool.requires_approval and not self._auto_approve:
                    approved = await self._request_approval(
                        tool_name, arguments, send_event
                    )
                    if not approved:
                        deny_msg = f"User denied execution of {tool_name}"
                        self.context.add_tool_result(tool_name, deny_msg)
                        self.context.complete_step(step["step_number"], "failed")
                        await send_event("tool_result", {
                            "tool_name": tool_name,
                            "result": deny_msg,
                            "is_error": True,
                            "step": step,
                        })
                        continue

                # Execute the tool
                tool_context = ToolContext(
                    working_directory=self.context.working_directory,
                    allowed_directories=[self.context.working_directory],
                    event_callback=send_event,
                )

                try:
                    result: ToolResult = await tool.execute(arguments, tool_context)
                except Exception as e:
                    logger.exception(f"Tool {tool_name} crashed")
                    result = ToolResult(output=f"Tool crashed: {e}", is_error=True)

                # Record result in context
                self.context.add_tool_result(tool_name, result.output)
                if self._save_msg:
                    await self._save_msg("tool_result", result.output[:5000], tool_name)

                # Track file changes
                if result.metadata.get("event") == "file_changed":
                    path = result.metadata.get("path", "")
                    if path:
                        self.context.track_file_change(path)
                        await send_event("file_changed", {
                            "path": path,
                            "action": result.metadata.get("action", "modified"),
                        })

                # Update step status
                status = "done" if not result.is_error else "failed"
                self.context.complete_step(step["step_number"], status)

                # Notify frontend about tool result
                event_data = {
                    "tool_name": tool_name,
                    "result": result.output[:5000],  # Truncate for WS
                    "is_error": result.is_error,
                    "step": step,
                }
                # Forward diff data if available (for diff view)
                if result.metadata.get("old_content") is not None:
                    event_data["old_content"] = result.metadata["old_content"][:5000]
                    event_data["new_content"] = result.metadata["new_content"][:5000]
                await send_event("tool_result", event_data)

                # Continue loop — LLM will see the tool result and decide next action

        # Max iterations reached
        if iteration >= self.max_iterations:
            msg = f"Reached maximum iterations ({self.max_iterations}). Stopping."
            await send_event("error", {"content": msg})
            self.context.add_assistant_message(msg)

    async def _request_approval(
        self,
        tool_name: str,
        arguments: dict[str, Any],
        send_event: EventCallback,
    ) -> bool:
        """Request user approval for a tool execution. Returns True if approved."""
        import uuid

        request_id = str(uuid.uuid4())

        await send_event("approval_request", {
            "request_id": request_id,
            "tool_name": tool_name,
            "command": arguments.get("command", str(arguments)),
            "working_directory": self.context.working_directory,
        })

        # Wait for approval response (set by WebSocket handler)
        self._pending_approval = asyncio.get_event_loop().create_future()

        try:
            result = await asyncio.wait_for(self._pending_approval, timeout=300)
            return result  # True = approved, False = denied
        except asyncio.TimeoutError:
            logger.warning("Approval timed out")
            return False
        except asyncio.CancelledError:
            return False

    def resolve_approval(self, approved: bool) -> None:
        """Resolve a pending approval request."""
        if self._pending_approval and not self._pending_approval.done():
            self._pending_approval.set_result(approved)
