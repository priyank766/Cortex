"""Pydantic models for all API contracts."""
from __future__ import annotations

import uuid
from datetime import datetime
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


# ──────────────────── Enums ────────────────────

class MessageRole(str, Enum):
    USER = "user"
    ASSISTANT = "assistant"
    SYSTEM = "system"
    TOOL_CALL = "tool_call"
    TOOL_RESULT = "tool_result"


class StepStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    DONE = "done"
    FAILED = "failed"


class ApprovalStatus(str, Enum):
    PENDING = "pending"
    APPROVED = "approved"
    DENIED = "denied"


# ──────────────────── Messages ────────────────────

class ChatMessage(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    role: MessageRole
    content: str = ""
    timestamp: str = Field(default_factory=lambda: datetime.now().isoformat())
    metadata: dict[str, Any] = Field(default_factory=dict)


class ToolCallMessage(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    tool_name: str
    arguments: dict[str, Any] = Field(default_factory=dict)
    status: StepStatus = StepStatus.RUNNING


class ToolResultMessage(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    tool_call_id: str
    tool_name: str
    result: str = ""
    is_error: bool = False


# ──────────────────── Agent Steps ────────────────────

class AgentStep(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    step_number: int
    description: str
    status: StepStatus = StepStatus.PENDING
    tool_name: str | None = None
    tool_args: dict[str, Any] | None = None
    result: str | None = None


# ──────────────────── WebSocket Events ────────────────────

class WSEventType(str, Enum):
    # Client → Server
    USER_MESSAGE = "user_message"
    APPROVAL_RESPONSE = "approval_response"
    CANCEL = "cancel"

    # Server → Client
    ASSISTANT_CHUNK = "assistant_chunk"
    ASSISTANT_DONE = "assistant_done"
    THINKING = "thinking"
    TOOL_CALL = "tool_call"
    TOOL_RESULT = "tool_result"
    STEP_UPDATE = "step_update"
    APPROVAL_REQUEST = "approval_request"
    ERROR = "error"
    FILE_CHANGED = "file_changed"


class WSEvent(BaseModel):
    type: WSEventType
    data: dict[str, Any] = Field(default_factory=dict)


# ──────────────────── API Models ────────────────────

class FolderSelectRequest(BaseModel):
    path: str


class FolderSelectResponse(BaseModel):
    path: str
    exists: bool
    file_count: int = 0
    total_size_mb: float = 0.0


class ConversationInfo(BaseModel):
    id: str
    title: str = "New Conversation"
    created_at: str = Field(default_factory=lambda: datetime.now().isoformat())
    message_count: int = 0
    folder_path: str | None = None


class ApprovalRequest(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    tool_name: str
    command: str
    working_directory: str
    risk_level: str = "medium"


class ApprovalResponse(BaseModel):
    request_id: str
    status: ApprovalStatus
    remember: bool = False  # "Always allow" flag
