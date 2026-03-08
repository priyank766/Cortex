# Cortex

Cortex is an open-source agent workspace built for operating inside a real project folder instead of stopping at chat. It combines a React frontend, a FastAPI backend, scoped file access, persistent conversation state, and sandboxed shell execution so the agent can inspect files, take actions, and surface everything it does.

## Screenshots

### Workspace and analysis flow

<img width="1916" height="1079" alt="Screenshot 2026-03-06 111616" src="https://github.com/user-attachments/assets/2becef71-d4b7-4a30-9eee-32efbf0b5369" />

### Tool execution and artifact creation

<img width="1919" height="1079" alt="Screenshot 2026-03-06 111723" src="https://github.com/user-attachments/assets/276b00dc-54b6-4812-bed0-14520045b5b9" />

### File update workflow

<img width="1913" height="1079" alt="Screenshot 2026-03-06 112045" src="https://github.com/user-attachments/assets/8c463d84-0c7b-4549-a427-0b72037f6ddf" />


## Core Capabilities

- Runs a ReAct-style agent loop that can reason, choose tools, execute actions, and continue from results
- Restricts file access to the selected working directory
- Supports file read, write, list, and search operations
- Routes shell execution through Docker when available, with approval controls and host fallback
- Streams progress, tool calls, artifacts, diffs, and file updates to the UI in real time
- Persists conversations in SQLite
- Includes a `TEST/` workspace for repeatable demos and prompt validation

## Repository Structure

```text
Co-Work/
|-- backend/
|   |-- src/
|   |   |-- agent/
|   |   |-- llm/
|   |   |-- models/
|   |   |-- sandbox/
|   |   |-- tools/
|   |   |-- config.py
|   |   |-- database.py
|   |   `-- main.py
|   |-- tests/
|   |-- Dockerfile.sandbox
|   |-- pyproject.toml
|   `-- README.md
|-- frontend/
|   |-- public/
|   |-- src/
|   |   |-- hooks/
|   |   |-- utils/
|   |   |-- App.jsx
|   |   |-- index.css
|   |   `-- main.jsx
|   |-- package.json
|   `-- vite.config.js
|-- docs/
|-- TEST/
`-- README.md
```

## System Architecture

```mermaid
graph TB
    subgraph Frontend["Frontend (React + Vite)"]
        Chat[Chat Workspace]
        Files[File Tree and Preview]
        Progress[Progress and Artifacts]
        WSClient[WebSocket Hook]
        RESTClient[REST API Helpers]
    end

    subgraph Backend["Backend (FastAPI + Python)"]
        API[REST and WebSocket API]
        Agent[Agent Loop]
        Context[Agent Context]
        LLM[Gemini Provider]
        Tools[Tool Registry]
        DB[(SQLite Conversations)]
        Sandbox[Docker Sandbox Manager]
    end

    subgraph Tooling["Tools"]
        FileRead[file_read]
        FileWrite[file_write]
        FileList[file_list]
        FileSearch[file_search]
        ShellExec[shell_exec]
        WebSearch[web_search]
    end

    Chat -->|messages| WSClient
    Files --> RESTClient
    Progress --> WSClient
    WSClient -->|WebSocket| API
    RESTClient -->|HTTP| API
    API --> Agent
    Agent --> Context
    Agent --> LLM
    Agent --> Tools
    Agent --> DB
    Tools --> FileRead
    Tools --> FileWrite
    Tools --> FileList
    Tools --> FileSearch
    Tools --> ShellExec
    Tools --> WebSearch
    ShellExec --> Sandbox
    API -->|streamed results| WSClient
```

## Important Backend Files

- [backend/src/main.py](/C:/Users/Priyank/Documents/CODE/Co-Work/backend/src/main.py): FastAPI app setup, REST endpoints, WebSocket entrypoint, connection lifecycle, folder browsing, conversation APIs, and file preview support.
- [backend/src/agent/loop.py](/C:/Users/Priyank/Documents/CODE/Co-Work/backend/src/agent/loop.py): core ReAct loop that sends messages to the model, handles tool calls, requests approval, executes tools, and streams results back to the frontend.
- [backend/src/agent/context.py](/C:/Users/Priyank/Documents/CODE/Co-Work/backend/src/agent/context.py): conversation memory, progress steps, tracked file changes, and working-directory-bound state.
- [backend/src/llm/provider.py](/C:/Users/Priyank/Documents/CODE/Co-Work/backend/src/llm/provider.py): Gemini integration, tool-calling orchestration, and model-facing prompt behavior.
- [backend/src/tools/base.py](/C:/Users/Priyank/Documents/CODE/Co-Work/backend/src/tools/base.py): tool abstraction, registry, and shared execution context.
- [backend/src/tools/file_tools.py](/C:/Users/Priyank/Documents/CODE/Co-Work/backend/src/tools/file_tools.py): folder-scoped file read, write, list, and search operations.
- [backend/src/tools/shell_tool.py](/C:/Users/Priyank/Documents/CODE/Co-Work/backend/src/tools/shell_tool.py): shell execution tool with approval gating and Docker routing.
- [backend/src/tools/web_search_tool.py](/C:/Users/Priyank/Documents/CODE/Co-Work/backend/src/tools/web_search_tool.py): web search capability for non-local information needs.
- [backend/src/sandbox/__init__.py](/C:/Users/Priyank/Documents/CODE/Co-Work/backend/src/sandbox/__init__.py): Docker availability checks, container creation and reuse, cleanup, and command execution.
- [backend/src/database.py](/C:/Users/Priyank/Documents/CODE/Co-Work/backend/src/database.py): SQLite persistence for conversation history.
- [backend/src/models/schemas.py](/C:/Users/Priyank/Documents/CODE/Co-Work/backend/src/models/schemas.py): request and response schema definitions.
- [backend/src/config.py](/C:/Users/Priyank/Documents/CODE/Co-Work/backend/src/config.py): environment-backed runtime configuration.
- [backend/Dockerfile.sandbox](/C:/Users/Priyank/Documents/CODE/Co-Work/backend/Dockerfile.sandbox): Docker image used for sandboxed shell execution.

## Important Frontend Files

- [frontend/src/App.jsx](/C:/Users/Priyank/Documents/CODE/Co-Work/frontend/src/App.jsx): main workspace UI, layout, markdown rendering, file tree, progress sidebar, artifacts, folder browser, settings, and preview flows.
- [frontend/src/hooks/useWebSocket.js](/C:/Users/Priyank/Documents/CODE/Co-Work/frontend/src/hooks/useWebSocket.js): WebSocket lifecycle, event handling, optimistic user message updates, approvals, cancellation, and streaming state.
- [frontend/src/utils/api.js](/C:/Users/Priyank/Documents/CODE/Co-Work/frontend/src/utils/api.js): REST helpers for folder selection, browsing, previews, and conversation history.
- [frontend/src/index.css](/C:/Users/Priyank/Documents/CODE/Co-Work/frontend/src/index.css): design system and component styling for the full workspace.
- [frontend/src/main.jsx](/C:/Users/Priyank/Documents/CODE/Co-Work/frontend/src/main.jsx): React app bootstrap.
- [frontend/package.json](/C:/Users/Priyank/Documents/CODE/Co-Work/frontend/package.json): frontend dependencies and scripts.
- [frontend/vite.config.js](/C:/Users/Priyank/Documents/CODE/Co-Work/frontend/vite.config.js): Vite development and build configuration.

## Backend APIs

### REST Endpoints

- `GET /api/health`: basic service health check.
- `GET /api/conversations`: list saved conversations.
- `GET /api/conversations/{id}`: fetch one saved conversation.
- `DELETE /api/conversations/{id}`: delete a saved conversation.
- `GET /api/folder/drives`: list available drive roots for the folder browser.
- `GET /api/folder/cwd`: return the default starting path for the folder browser.
- `POST /api/folder/select`: validate a selected folder and return summary metadata.
- `POST /api/folder/browse`: list the contents of a directory for the folder browser.
- `GET /api/file/preview?path=...&working_dir=...`: preview a file inside the active workspace.

### WebSocket Channel

Endpoint:

- `ws://localhost:8000/ws/chat`

Client to server events:

- `user_message`: submit a prompt with working directory and optional conversation id.
- `approval_response`: approve or deny a pending shell command.
- `cancel`: stop the current agent run.

Server to client events:

- `thinking`: indicates the agent has started processing.
- `assistant_chunk`: streamed assistant text.
- `assistant_done`: end of assistant streaming.
- `tool_call`: tool invocation metadata for the UI.
- `tool_result`: tool output, status, and optional diff data.
- `approval_request`: explicit approval request for guarded commands.
- `file_changed`: artifact and file update notification.
- `file_tree_update`: real-time filesystem update event.
- `conversation_created`: newly created conversation id.
- `sandbox_status`: Docker or host execution status line.
- `error`: execution or orchestration error.

## Execution Flow

```text
1. User selects a folder in the frontend.
2. Frontend validates and browses it through REST endpoints.
3. User sends a prompt over WebSocket.
4. Backend creates or resumes conversation context.
5. Agent loop calls the model with tool declarations and message history.
6. If the model requests a tool, the backend validates and executes it.
7. File tools stay scoped to the selected folder.
8. Shell commands require approval and prefer Docker sandbox execution.
9. Results stream back as tool events, progress updates, artifact changes, and assistant text.
10. Conversation state is persisted for later reload.
```

## Running Locally

### Backend

```bash
cd backend
pip install uv
uv sync
uv run uvicorn src.main:app --reload --port 8000
```

### Frontend

```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`, connect a folder, and start a session.

## Demo Workspace

The `TEST/` directory is intentionally kept in the repository as a working demo dataset. It is useful for validating file reads, file writes, analysis tasks, and artifact generation without having to prepare a sample project first.

## Current State

Cortex already supports the core agent workflow end to end: folder-scoped file operations, shell execution with sandbox support, persistent conversations, live progress updates, diff-aware file changes, and artifact previews. The root README is intended as the full project overview, while the backend README stays focused on backend runtime behavior.
