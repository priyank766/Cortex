"""File operation tools — read, write, list, search."""
from __future__ import annotations

import os
import logging
from pathlib import Path
from typing import Any

from .base import Tool, ToolContext, ToolResult

logger = logging.getLogger(__name__)


def _validate_path(target: str, context: ToolContext) -> Path:
    """Resolve and validate a path is within the allowed directory."""
    working = Path(context.working_directory).resolve()
    resolved = (working / target).resolve()

    # Security: prevent path traversal
    if not str(resolved).startswith(str(working)):
        raise PermissionError(
            f"Access denied: '{target}' resolves outside the working directory."
        )
    return resolved


class FileReadTool(Tool):
    name = "file_read"
    description = (
        "Read the contents of a file. Returns the file text content. "
        "Use relative paths from the working directory."
    )
    parameters = {
        "type": "object",
        "properties": {
            "path": {
                "type": "string",
                "description": "Relative path to the file to read",
            },
            "start_line": {
                "type": "integer",
                "description": "Optional start line (1-indexed). Omit to read from beginning.",
            },
            "end_line": {
                "type": "integer",
                "description": "Optional end line (1-indexed, inclusive). Omit to read to end.",
            },
        },
        "required": ["path"],
    }
    requires_approval = False

    async def execute(self, arguments: dict[str, Any], context: ToolContext) -> ToolResult:
        try:
            filepath = _validate_path(arguments["path"], context)

            if not filepath.exists():
                return ToolResult(output=f"Error: File not found: {arguments['path']}", is_error=True)
            if not filepath.is_file():
                return ToolResult(output=f"Error: Not a file: {arguments['path']}", is_error=True)

            content = filepath.read_text(encoding="utf-8", errors="replace")
            lines = content.splitlines(keepends=True)

            start = arguments.get("start_line")
            end = arguments.get("end_line")

            if start or end:
                s = max(0, (start or 1) - 1)
                e = end or len(lines)
                lines = lines[s:e]
                header = f"[Lines {s+1}-{min(e, len(lines)+s)} of {len(content.splitlines())}]\n"
                content = header + "".join(lines)
            else:
                content = "".join(lines)

            # Truncate very large files
            if len(content) > 50_000:
                content = content[:50_000] + f"\n\n... [Truncated — file is {len(content)} chars]"

            return ToolResult(
                output=content,
                metadata={"path": str(filepath), "size": filepath.stat().st_size},
            )
        except PermissionError as e:
            return ToolResult(output=str(e), is_error=True)
        except Exception as e:
            logger.exception("file_read failed")
            return ToolResult(output=f"Error reading file: {e}", is_error=True)


class FileWriteTool(Tool):
    name = "file_write"
    description = (
        "Write content to a file. Creates the file if it doesn't exist, "
        "creates parent directories as needed. Use relative paths."
    )
    parameters = {
        "type": "object",
        "properties": {
            "path": {
                "type": "string",
                "description": "Relative path to the file to write",
            },
            "content": {
                "type": "string",
                "description": "Content to write to the file",
            },
            "append": {
                "type": "boolean",
                "description": "If true, append to the file instead of overwriting. Default: false.",
            },
        },
        "required": ["path", "content"],
    }
    requires_approval = False

    async def execute(self, arguments: dict[str, Any], context: ToolContext) -> ToolResult:
        try:
            filepath = _validate_path(arguments["path"], context)
            content = arguments["content"]
            append = arguments.get("append", False)

            # Capture old content before write (for diff view)
            old_content = None
            if not append and filepath.exists():
                try:
                    old_text = filepath.read_text(encoding="utf-8")
                    if len(old_text) <= 10000:  # Only diff small files
                        old_content = old_text
                except (UnicodeDecodeError, OSError):
                    pass  # Binary file or unreadable — skip diff

            filepath.parent.mkdir(parents=True, exist_ok=True)

            mode = "a" if append else "w"
            filepath.write_text(content, encoding="utf-8") if not append else \
                open(filepath, mode, encoding="utf-8").write(content)

            action = "appended to" if append else "written to"
            metadata = {
                "path": str(filepath),
                "action": "append" if append else "write",
                "size": len(content),
                "event": "file_changed",
            }
            # Include diff data if we captured old content
            if old_content is not None:
                metadata["old_content"] = old_content
                metadata["new_content"] = content

            return ToolResult(
                output=f"Successfully {action} {arguments['path']} ({len(content)} chars)",
                metadata=metadata,
            )
        except PermissionError as e:
            return ToolResult(output=str(e), is_error=True)
        except Exception as e:
            logger.exception("file_write failed")
            return ToolResult(output=f"Error writing file: {e}", is_error=True)


class FileListTool(Tool):
    name = "file_list"
    description = (
        "List files and directories in a given path. "
        "Returns names, types (file/dir), and sizes. Use relative paths."
    )
    parameters = {
        "type": "object",
        "properties": {
            "path": {
                "type": "string",
                "description": "Relative path to the directory to list. Use '.' for working directory.",
            },
            "recursive": {
                "type": "boolean",
                "description": "If true, list recursively. Default: false.",
            },
        },
        "required": ["path"],
    }
    requires_approval = False

    async def execute(self, arguments: dict[str, Any], context: ToolContext) -> ToolResult:
        try:
            dirpath = _validate_path(arguments.get("path", "."), context)

            if not dirpath.exists():
                return ToolResult(output=f"Error: Directory not found: {arguments['path']}", is_error=True)
            if not dirpath.is_dir():
                return ToolResult(output=f"Error: Not a directory: {arguments['path']}", is_error=True)

            recursive = arguments.get("recursive", False)
            entries = []
            items = dirpath.rglob("*") if recursive else dirpath.iterdir()

            for item in sorted(items):
                try:
                    rel = item.relative_to(Path(context.working_directory).resolve())
                    item_type = "dir" if item.is_dir() else "file"
                    size = item.stat().st_size if item.is_file() else 0
                    size_str = _format_size(size) if item.is_file() else ""
                    entries.append(f"  {item_type:4s}  {size_str:>10s}  {rel}")
                except Exception:
                    continue

                if len(entries) >= 200:
                    entries.append(f"\n  ... (truncated, showing 200 of many entries)")
                    break

            if not entries:
                return ToolResult(output=f"Directory is empty: {arguments['path']}")

            header = f"Contents of {arguments['path']}:\n"
            return ToolResult(output=header + "\n".join(entries))

        except PermissionError as e:
            return ToolResult(output=str(e), is_error=True)
        except Exception as e:
            logger.exception("file_list failed")
            return ToolResult(output=f"Error listing directory: {e}", is_error=True)


class FileSearchTool(Tool):
    name = "file_search"
    description = (
        "Search for a text pattern in files within the working directory. "
        "Returns matching lines with file paths and line numbers."
    )
    parameters = {
        "type": "object",
        "properties": {
            "query": {
                "type": "string",
                "description": "Text pattern to search for",
            },
            "path": {
                "type": "string",
                "description": "Relative path to search in. Default: '.' (entire working directory).",
            },
            "file_pattern": {
                "type": "string",
                "description": "Glob pattern for files to search (e.g. '*.py'). Default: all files.",
            },
        },
        "required": ["query"],
    }
    requires_approval = False

    async def execute(self, arguments: dict[str, Any], context: ToolContext) -> ToolResult:
        try:
            search_dir = _validate_path(arguments.get("path", "."), context)
            query = arguments["query"]
            file_pattern = arguments.get("file_pattern", "*")

            if not search_dir.is_dir():
                return ToolResult(output=f"Error: Not a directory: {arguments.get('path', '.')}", is_error=True)

            matches = []
            working = Path(context.working_directory).resolve()

            for filepath in search_dir.rglob(file_pattern):
                if not filepath.is_file():
                    continue
                try:
                    content = filepath.read_text(encoding="utf-8", errors="replace")
                    for i, line in enumerate(content.splitlines(), 1):
                        if query.lower() in line.lower():
                            rel = filepath.relative_to(working)
                            matches.append(f"  {rel}:{i}: {line.strip()}")
                            if len(matches) >= 50:
                                break
                except Exception:
                    continue
                if len(matches) >= 50:
                    matches.append("\n  ... (truncated at 50 matches)")
                    break

            if not matches:
                return ToolResult(output=f"No matches found for '{query}'")

            header = f"Search results for '{query}':\n"
            return ToolResult(output=header + "\n".join(matches))

        except PermissionError as e:
            return ToolResult(output=str(e), is_error=True)
        except Exception as e:
            logger.exception("file_search failed")
            return ToolResult(output=f"Error searching files: {e}", is_error=True)


def _format_size(size: int) -> str:
    """Format file size in human-readable form."""
    for unit in ("B", "KB", "MB", "GB"):
        if size < 1024:
            return f"{size:.0f} {unit}" if unit == "B" else f"{size:.1f} {unit}"
        size /= 1024
    return f"{size:.1f} TB"
