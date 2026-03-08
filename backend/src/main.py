"""Cortex Backend — FastAPI entry point with WebSocket agent communication."""
from __future__ import annotations

import asyncio
import json
import logging
import os
import subprocess
from pathlib import Path
from typing import Any

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler

from .config import settings
from .llm.provider import GeminiProvider
from .llm.ollama_provider import OllamaProvider
from .tools.base import ToolRegistry, ToolContext
from .tools.file_tools import FileReadTool, FileWriteTool, FileListTool, FileSearchTool
from .tools.shell_tool import ShellExecuteTool
from .tools.web_search_tool import WebSearchTool
from .agent.loop import AgentLoop
from .agent.context import AgentContext
from . import database as db
from .sandbox import is_docker_available, ensure_container, stop_container, reset_container, SANDBOX_IMAGE, CONTAINER_PREFIX

# ──────────────────── Logging ────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(name)s] %(levelname)s: %(message)s",
)
logger = logging.getLogger("cortex")

# ──────────────────── App Setup ────────────────────
app = FastAPI(
    title="Cortex",
    description="LLM Agent Workspace with Sandboxed Execution",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ──────────────────── Tool Registry ────────────────────
tool_registry = ToolRegistry()
tool_registry.register(FileReadTool())
tool_registry.register(FileWriteTool())
tool_registry.register(FileListTool())
tool_registry.register(FileSearchTool())
tool_registry.register(ShellExecuteTool())
tool_registry.register(WebSearchTool())

# ──────────────────── State ────────────────────
# In-memory session state (per WebSocket connection)
active_agents: dict[str, AgentLoop] = {}


# ──────────────────── DB Startup ────────────────────

@app.on_event("startup")
async def startup():
    await db.init_db()
    # Docker sandbox availability check — shows in backend logs on boot
    if is_docker_available():
        logger.info(f"--------Docker sandbox: READY (image: {SANDBOX_IMAGE})--------\n")
    else:
        logger.warning("--------Docker sandbox: UNAVAILABLE — shell commands will run on host--------\n")


@app.on_event("shutdown")
async def shutdown():
    """Stop all running sandbox containers on server shutdown.
    --rm flag auto-removes them, so next session starts with a clean slate.
    """
    if not is_docker_available():
        return
    result = await asyncio.to_thread(
        subprocess.run,
        ["docker", "ps", "-q", "--filter", f"name={CONTAINER_PREFIX}"],
        capture_output=True, text=True,
    )
    container_ids = [c for c in result.stdout.strip().split("\n") if c]
    if container_ids:
        logger.info(f"---------- Stopping {len(container_ids)} sandbox container(s) on shutdown...----------")
        for cid in container_ids:
            await asyncio.to_thread(
                subprocess.run,
                ["docker", "stop", cid],
                capture_output=True, text=True,
            )
        logger.info("----------All sandbox containers stopped.----------")


# ──────────────────── REST Endpoints ────────────────────

class FolderRequest(BaseModel):
    path: str


@app.get("/api/health")
async def health():
    return {"status": "ok", "version": "0.1.0"}


# ──────────────── Conversation REST Endpoints ────────────────

@app.get("/api/conversations")
async def list_conversations():
    convos = await db.list_conversations()
    return {"conversations": convos}


@app.get("/api/conversations/{conv_id}")
async def get_conversation(conv_id: str):
    conv = await db.get_conversation(conv_id)
    if not conv:
        return JSONResponse(status_code=404, content={"error": "Not found"})
    return conv


@app.delete("/api/conversations/{conv_id}")
async def delete_conversation(conv_id: str):
    deleted = await db.delete_conversation(conv_id)
    if not deleted:
        return JSONResponse(status_code=404, content={"error": "Not found"})
    return {"deleted": True}


@app.get("/api/folder/drives")
async def list_drives():
    """List available drives/roots for the folder browser."""
    import platform
    import string

    if platform.system() == "Windows":
        drives = []
        for letter in string.ascii_uppercase:
            drive_path = f"{letter}:\\"
            if Path(drive_path).exists():
                drives.append({"name": f"{letter}:\\", "path": drive_path})
        return {"drives": drives}
    else:
        return {"drives": [{"name": "/", "path": "/"}]}


@app.get("/api/folder/cwd")
async def get_cwd():
    """Return parent of the backend's cwd as the default folder browser start (Co-Work dir)."""
    return {"path": str(Path(os.getcwd()).parent.resolve())}


@app.post("/api/folder/select")
async def select_folder(req: FolderRequest):
    """Validate and get info about a folder the user wants to work in."""
    folder = Path(req.path).resolve()

    if not folder.exists():
        return JSONResponse(
            status_code=400,
            content={"error": f"Folder does not exist: {req.path}"},
        )

    if not folder.is_dir():
        return JSONResponse(
            status_code=400,
            content={"error": f"Not a directory: {req.path}"},
        )

    # Count files and total size
    file_count = 0
    total_size = 0
    try:
        for item in folder.rglob("*"):
            if item.is_file():
                file_count += 1
                total_size += item.stat().st_size
    except PermissionError:
        pass

    return {
        "path": str(folder),
        "exists": True,
        "file_count": file_count,
        "total_size_mb": round(total_size / (1024 * 1024), 2),
    }


@app.post("/api/folder/browse")
async def browse_folder(req: FolderRequest):
    """List contents of a directory for the folder browser."""
    folder = Path(req.path).resolve()

    if not folder.exists() or not folder.is_dir():
        return JSONResponse(
            status_code=400,
            content={"error": "Invalid directory"},
        )

    items = []
    try:
        for item in sorted(folder.iterdir()):
            try:
                items.append({
                    "name": item.name,
                    "path": str(item),
                    "is_dir": item.is_dir(),
                    "size": item.stat().st_size if item.is_file() else 0,
                })
            except PermissionError:
                continue
    except PermissionError:
        return JSONResponse(
            status_code=403,
            content={"error": "Permission denied"},
        )

    return {"items": items, "current_path": str(folder)}


@app.get("/api/file/preview")
async def preview_file(path: str, working_dir: str):
    """Preview a file's contents (for the artifacts pane)."""
    working = Path(working_dir).resolve()
    filepath = Path(path).resolve()

    # Security: ensure file is within working directory
    if not str(filepath).startswith(str(working)):
        return JSONResponse(
            status_code=403,
            content={"error": "Access denied: file outside working directory"},
        )

    if not filepath.exists() or not filepath.is_file():
        return JSONResponse(status_code=404, content={"error": "File not found"})

    try:
        content = filepath.read_text(encoding="utf-8", errors="replace")
        if len(content) > 100_000:
            content = content[:100_000] + "\n\n... [Truncated]"

        return {
            "path": str(filepath),
            "name": filepath.name,
            "content": content,
            "size": filepath.stat().st_size,
            "extension": filepath.suffix,
        }
    except Exception as e:
        return JSONResponse(status_code=500, content={"error": str(e)})


# ──────────────────── WebSocket Handler ────────────────────

@app.websocket("/ws/chat")
async def websocket_chat(ws: WebSocket):
    """
    Main WebSocket endpoint for agent communication.

    Protocol:
    Client sends: { "type": "user_message", "data": { "content": "...", "working_directory": "..." } }
    Client sends: { "type": "approval_response", "data": { "approved": true/false } }
    Client sends: { "type": "cancel", "data": {} }

    Server sends: { "type": "thinking", "data": { "content": "..." } }
    Server sends: { "type": "assistant_chunk", "data": { "content": "..." } }
    Server sends: { "type": "assistant_done", "data": {} }
    Server sends: { "type": "tool_call", "data": { ... } }
    Server sends: { "type": "tool_result", "data": { ... } }
    Server sends: { "type": "approval_request", "data": { ... } }
    Server sends: { "type": "file_changed", "data": { "path": "...", "action": "..." } }
    Server sends: { "type": "error", "data": { "content": "..." } }
    """
    await ws.accept()
    logger.info("WebSocket client connected")

    session_id = id(ws)
    agent_context: AgentContext | None = None
    agent_loop: AgentLoop | None = None
    conversation_id: str | None = None
    working_dir: str | None = None
    fs_observer: Observer | None = None
    # Per-session settings (updated via settings_update event from frontend)
    session_settings: dict[str, Any] = {
        "custom_instructions": "",
        "model": "",
        "max_iterations": 0,
        "auto_approve": False,
    }

    async def send_event(event_type: str, data: dict[str, Any]) -> None:
        """Send a WebSocket event to the client."""
        try:
            await ws.send_json({"type": event_type, "data": data})
        except Exception as e:
            logger.error(f"Failed to send WS event: {e}")

    async def save_msg(role: str, content: str = "", tool_name: str = "", arguments: dict | None = None) -> None:
        """Persist a message to the database."""
        if conversation_id:
            try:
                await db.save_message(conversation_id, role, content, tool_name, arguments)
            except Exception as e:
                logger.error(f"Failed to save message: {e}")

    def start_file_watcher(watch_dir: str) -> None:
        """Start a watchdog observer for real-time file tree updates."""
        nonlocal fs_observer
        # Stop existing observer if switching directories
        if fs_observer and fs_observer.is_alive():
            fs_observer.stop()
            fs_observer.join()

        loop = asyncio.get_event_loop()

        class _Handler(FileSystemEventHandler):
            def _push(self, event_type: str, src: str, dest: str = ""):
                if any(p in src for p in [".git", "__pycache__", ".pyc"]):
                    return
                data = {"event": event_type, "path": src}
                if dest:
                    data["dest"] = dest
                asyncio.run_coroutine_threadsafe(
                    send_event("file_tree_update", data), loop
                )

            def on_created(self, e):
                if not e.is_directory:
                    self._push("created", e.src_path)

            def on_deleted(self, e):
                if not e.is_directory:
                    self._push("deleted", e.src_path)

            def on_modified(self, e):
                if not e.is_directory:
                    self._push("modified", e.src_path)

            def on_moved(self, e):
                self._push("moved", e.src_path, e.dest_path)

        observer = Observer()
        observer.schedule(_Handler(), watch_dir, recursive=True)
        observer.start()
        fs_observer = observer
        logger.info(f"File watcher started on: {watch_dir}")

    try:
        while True:
            raw = await ws.receive_text()
            msg = json.loads(raw)
            event_type = msg.get("type", "")
            data = msg.get("data", {})

            if event_type == "user_message":
                content = data.get("content", "").strip()
                working_dir = data.get("working_directory", "").strip()
                req_conv_id = data.get("conversation_id", "").strip()

                if not content:
                    await send_event("error", {"content": "Empty message"})
                    continue

                if not working_dir:
                    await send_event("error", {"content": "No working directory selected"})
                    continue

                # Validate working directory exists
                if not Path(working_dir).is_dir():
                    await send_event("error", {
                        "content": f"Working directory does not exist: {working_dir}"
                    })
                    continue

                # Create or load conversation
                if req_conv_id:
                    conversation_id = req_conv_id
                elif not conversation_id:
                    # Auto-title from first message (first 60 chars)
                    title = content[:60] + ("..." if len(content) > 60 else "")
                    conversation_id = await db.create_conversation(working_dir, title)
                    await send_event("conversation_created", {"conversation_id": conversation_id, "title": title})

                # Save user message
                await save_msg("user", content)

                # Create or reuse agent context for this session
                if agent_context is None or agent_context.working_directory != working_dir:
                    agent_context = AgentContext(working_directory=working_dir)
                    start_file_watcher(working_dir)
                    # Pre-warm Docker container in background so LLM shell calls run instantly
                    if is_docker_available():
                        logger.info(f"Pre-warming sandbox container for: {working_dir}")
                        asyncio.create_task(ensure_container(working_dir))

                # Create LLM provider and agent loop
                if settings.LLM_PROVIDER.lower() == "ollama":
                    llm = OllamaProvider(
                        model_override=session_settings.get("model") or None,
                        custom_instructions=session_settings.get("custom_instructions") or "",
                    )
                else:
                    llm = GeminiProvider(
                        model_override=session_settings.get("model") or None,
                        custom_instructions=session_settings.get("custom_instructions") or "",
                    )
                agent_loop = AgentLoop(
                    llm=llm,
                    tool_registry=tool_registry,
                    context=agent_context,
                    save_message_callback=save_msg,
                    # Auto-approve when Docker sandbox is active (already isolated).
                    # User can override via Settings toggle.
                    auto_approve=session_settings.get("auto_approve") or is_docker_available(),
                    max_iterations=session_settings.get("max_iterations") or None,
                )
                active_agents[str(session_id)] = agent_loop

                # Run agent loop (non-blocking)
                try:
                    await agent_loop.run(content, send_event)
                except Exception as e:
                    logger.exception("Agent loop error")
                    await send_event("error", {"content": f"Agent error: {str(e)}"})
                finally:
                    active_agents.pop(str(session_id), None)

            elif event_type == "approval_response":
                approved = data.get("approved", False)
                if agent_loop:
                    agent_loop.resolve_approval(approved)

            elif event_type == "cancel":
                if agent_loop:
                    agent_loop.cancel()
                    await send_event("assistant_done", {"content": "Cancelled by user."})

            elif event_type == "settings_update":
                # Update per-session settings from the frontend
                for key in ("custom_instructions", "model", "max_iterations", "auto_approve"):
                    if key in data:
                        session_settings[key] = data[key]
                logger.info(f"Session settings updated: {session_settings}")
                await send_event("settings_ack", {"settings": session_settings})

    except WebSocketDisconnect:
        logger.info("WebSocket client disconnected")
        active_agents.pop(str(session_id), None)
        if fs_observer and fs_observer.is_alive():
            fs_observer.stop()
            fs_observer.join()
        # Reset sandbox (clean temp/cache) — container stays alive for fast reuse
        if working_dir and is_docker_available():
            logger.info(f"Resetting sandbox for: {working_dir}")
            asyncio.create_task(reset_container(working_dir))
    except Exception as e:
        logger.exception("WebSocket error")
        active_agents.pop(str(session_id), None)
        if fs_observer and fs_observer.is_alive():
            fs_observer.stop()
            fs_observer.join()
        if working_dir and is_docker_available():
            asyncio.create_task(reset_container(working_dir))
