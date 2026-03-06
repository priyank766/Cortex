# Cortex Backend

The Cortex backend is a FastAPI service that runs the agent loop, exposes REST and WebSocket endpoints, enforces folder-scoped access, persists conversation state, and routes shell commands through a Docker sandbox when available.

## Core Responsibilities

- host the real-time agent session over WebSocket
- expose REST endpoints for health, folders, previews, and conversation history
- maintain conversation context and progress tracking
- register and execute tools
- enforce filesystem boundaries for all file operations
- isolate shell execution in Docker with host fallback when Docker is unavailable
- persist sessions in SQLite

# Agent Architecture

The backend agent is implemented as a ReAct-style state machine where the model decides whether to answer directly, call a tool, wait for approval, or continue iterating from tool output.

```mermaid
stateDiagram-v2
    [*] --> ReceiveMessage
    ReceiveMessage --> LoadContext
    LoadContext --> Think
    Think --> Respond: plain answer
    Think --> ToolCall: needs tool
    Think --> Fail: provider error

    ToolCall --> ApprovalCheck: requires approval
    ToolCall --> ExecuteTool: no approval needed
    ApprovalCheck --> ExecuteTool: approved
    ApprovalCheck --> ToolDenied: denied

    ExecuteTool --> RecordResult
    RecordResult --> Think: continue loop
    ToolDenied --> Think: re-plan

    Respond --> PersistConversation
    RecordResult --> PersistConversation
    Fail --> PersistConversation
    PersistConversation --> StreamEvents
    StreamEvents --> [*]
```

# Sandbox Architecture

The shell execution path prefers Docker isolation and falls back to host execution only when Docker is unavailable.

```mermaid
graph TB
    subgraph API["FastAPI Runtime"]
        WS[WebSocket Session]
        Loop[Agent Loop]
        Registry[Tool Registry]
    end

    subgraph Tools["Execution Tools"]
        Shell[shell_exec]
        Files[file_read / file_write / file_list / file_search]
        Web[web_search]
    end

    subgraph SandboxLayer["Sandbox Layer"]
        Check[Docker Availability Check]
        Ensure[Ensure or Reuse Container]
        Exec[Execute Command]
        Host[Host Fallback]
    end

    subgraph Storage["Persistence"]
        DB[(SQLite)]
    end

    WS --> Loop
    Loop --> Registry
    Registry --> Shell
    Registry --> Files
    Registry --> Web
    Shell --> Check
    Check -->|Docker available| Ensure
    Ensure --> Exec
    Check -->|Docker unavailable| Host
    Exec --> Loop
    Host --> Loop
    Loop --> DB
```

## Main Modules

```text
backend/
|-- src/main.py                FastAPI app, REST routes, WebSocket entrypoint
|-- src/agent/context.py       Conversation history, steps, changed files
|-- src/agent/loop.py          ReAct loop and approval handling
|-- src/llm/provider.py        Model integration and tool-calling responses
|-- src/tools/file_tools.py    Folder-scoped file operations
|-- src/tools/shell_tool.py    Shell execution with sandbox routing
|-- src/tools/web_search_tool.py
|-- src/sandbox/__init__.py    Docker lifecycle and command execution helpers
|-- src/database.py            SQLite persistence
|-- Dockerfile.sandbox         Prebuilt sandbox image definition
```

## API Surface

### REST

- `GET /api/health`
- `GET /api/conversations`
- `GET /api/conversations/{id}`
- `DELETE /api/conversations/{id}`
- `GET /api/folder/drives`
- `GET /api/folder/cwd`
- `POST /api/folder/select`
- `POST /api/folder/browse`
- `GET /api/file/preview?path=...&working_dir=...`

### WebSocket events

Client to server:

- `user_message`
- `approval_response`
- `cancel`

Server to client:

- `thinking`
- `assistant_chunk`
- `assistant_done`
- `tool_call`
- `tool_result`
- `approval_request`
- `file_changed`
- `sandbox_status`
- `conversation_created`
- `file_tree_update`
- `error`

## Local Development

### Requirements

- Python 3.11+
- `uv`
- Docker Desktop for sandboxed shell execution
- Gemini API key in `backend/.env`

### Install

```bash
cd backend
uv sync
```

### Run the server

```bash
uv run uvicorn src.main:app --reload --port 8000
```

### Run tests

```bash
uv run pytest
```

## Safety Model

- all file paths are resolved relative to the active working directory
- path traversal outside the selected folder is blocked
- shell execution is approval-gated unless auto-approve is explicitly enabled
- Docker containers run with limited CPU, memory, and no network access
- large file reads and command outputs are truncated to protect the session
- the agent loop is capped by maximum iterations to prevent runaway execution
