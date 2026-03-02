"""SQLite database for conversation persistence."""
from __future__ import annotations

import json
import logging
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any

import aiosqlite

logger = logging.getLogger(__name__)

# Database file location
DB_PATH = Path(__file__).parent.parent / "cortex.db"


async def init_db() -> None:
    """Initialize the database schema."""
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            CREATE TABLE IF NOT EXISTS conversations (
                id TEXT PRIMARY KEY,
                title TEXT NOT NULL DEFAULT 'New Conversation',
                working_directory TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                conversation_id TEXT NOT NULL,
                role TEXT NOT NULL,
                content TEXT DEFAULT '',
                tool_name TEXT DEFAULT '',
                arguments TEXT DEFAULT '{}',
                raw_parts_blob BLOB DEFAULT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY (conversation_id) REFERENCES conversations(id) ON DELETE CASCADE
            )
        """)
        await db.commit()
    logger.info(f"Database initialized at {DB_PATH}")


async def create_conversation(working_directory: str, title: str = "New Conversation") -> str:
    """Create a new conversation and return its ID."""
    conv_id = str(uuid.uuid4())
    now = datetime.utcnow().isoformat()

    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "INSERT INTO conversations (id, title, working_directory, created_at, updated_at) VALUES (?, ?, ?, ?, ?)",
            (conv_id, title, working_directory, now, now),
        )
        await db.commit()

    logger.info(f"Created conversation {conv_id}: {title}")
    return conv_id


async def update_conversation_title(conv_id: str, title: str) -> None:
    """Update a conversation's title."""
    now = datetime.utcnow().isoformat()
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "UPDATE conversations SET title = ?, updated_at = ? WHERE id = ?",
            (title, now, conv_id),
        )
        await db.commit()


async def update_conversation_timestamp(conv_id: str) -> None:
    """Touch the updated_at timestamp."""
    now = datetime.utcnow().isoformat()
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "UPDATE conversations SET updated_at = ? WHERE id = ?",
            (now, conv_id),
        )
        await db.commit()


async def list_conversations() -> list[dict[str, Any]]:
    """List all conversations, newest first."""
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute(
            "SELECT id, title, working_directory, created_at, updated_at FROM conversations ORDER BY updated_at DESC"
        )
        rows = await cursor.fetchall()
        return [dict(row) for row in rows]


async def get_conversation(conv_id: str) -> dict[str, Any] | None:
    """Get a single conversation with its messages."""
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row

        cursor = await db.execute(
            "SELECT id, title, working_directory, created_at, updated_at FROM conversations WHERE id = ?",
            (conv_id,),
        )
        conv = await cursor.fetchone()
        if not conv:
            return None

        cursor = await db.execute(
            "SELECT role, content, tool_name, arguments, raw_parts_blob, created_at FROM messages WHERE conversation_id = ? ORDER BY id ASC",
            (conv_id,),
        )
        rows = await cursor.fetchall()

        messages = []
        for row in rows:
            msg: dict[str, Any] = {
                "role": row["role"],
                "content": row["content"] or "",
            }
            if row["tool_name"]:
                msg["tool_name"] = row["tool_name"]
            if row["arguments"] and row["arguments"] != "{}":
                try:
                    msg["arguments"] = json.loads(row["arguments"])
                except json.JSONDecodeError:
                    msg["arguments"] = {}
            # raw_parts_blob is stored but not loaded here — it's only needed
            # by the LLM provider internally during active sessions
            messages.append(msg)

        return {
            **dict(conv),
            "messages": messages,
        }


async def save_message(
    conv_id: str,
    role: str,
    content: str = "",
    tool_name: str = "",
    arguments: dict[str, Any] | None = None,
    raw_parts_blob: bytes | None = None,
) -> None:
    """Save a message to a conversation."""
    now = datetime.utcnow().isoformat()
    args_json = json.dumps(arguments or {}, default=str)

    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            """INSERT INTO messages (conversation_id, role, content, tool_name, arguments, raw_parts_blob, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (conv_id, role, content, tool_name, args_json, raw_parts_blob, now),
        )
        await db.execute(
            "UPDATE conversations SET updated_at = ? WHERE id = ?",
            (now, conv_id),
        )
        await db.commit()


async def delete_conversation(conv_id: str) -> bool:
    """Delete a conversation and its messages."""
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute("DELETE FROM conversations WHERE id = ?", (conv_id,))
        await db.execute("DELETE FROM messages WHERE conversation_id = ?", (conv_id,))
        await db.commit()
        return cursor.rowcount > 0
