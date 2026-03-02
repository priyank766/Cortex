# Cortex — Implementation Plan

> Open-source LLM agent workspace with sandboxed execution.

---

## Architecture

```
┌──────────────────────────────────────────────────────────┐
│                React Frontend (Vite)                      │
│                                                          │
│  ┌──────────┐ ┌──────────────┐ ┌──────────────────────┐ │
│  │ Sidebar  │ │  Chat Panel  │ │ Progress + Artifacts │ │
│  │ • Folder │ │  • Messages  │ │ • Task steps         │ │
│  │ • Files  │ │  • Markdown  │ │ • Changed files      │ │
│  │          │ │  • Tools     │ │ • File preview       │ │
│  └──────────┘ └──────────────┘ └──────────────────────┘ │
└──────────────────┬───────────────────────────────────────┘
                   │ WebSocket (streaming) + REST
┌──────────────────▼───────────────────────────────────────┐
│                Python / FastAPI Backend                    │
│                                                          │
│  Agent Loop (ReAct) ──→ Tool Registry ──→ Tool Execution │
│       ↕                      ↕                           │
│  LLM Provider (Gemini)   Sandbox Manager                 │
│                                                          │
│  Tools:                                                  │
│  ├── file_read    (read file contents)                   │
│  ├── file_write   (create/write files)                   │
│  ├── file_list    (list directory)                       │
│  ├── file_search  (grep-like search)                     │
│  └── shell_exec   (run commands — requires approval)     │
└──────────────────────────────────────────────────────────┘
```

## Project Structure

```
Co-Work/
├── backend/
│   ├── pyproject.toml          # uv project config + deps
│   ├── .env                    # GEMINI_API_KEY (gitignored)
│   └── src/
│       ├── main.py             # FastAPI + WebSocket + REST
│       ├── config.py           # Settings from .env
│       ├── llm/provider.py     # Gemini API (tool calling + streaming)
│       ├── agent/loop.py       # ReAct agent engine
│       ├── agent/context.py    # Conversation + step tracking
│       ├── tools/base.py       # Tool abstract class + registry
│       ├── tools/file_tools.py # file_read/write/list/search
│       ├── tools/shell_tool.py # Shell exec with approval
│       └── models/schemas.py   # Pydantic models
│
├── frontend/
│   ├── package.json
│   ├── vite.config.js
│   ├── index.html
│   └── src/
│       ├── App.jsx             # Full UI (3-panel layout)
│       ├── index.css           # Design system (warm-neutral dark)
│       ├── hooks/useWebSocket.js  # Agent WebSocket communication
│       └── utils/api.js        # REST API helpers
│
├── docs/                       # You are here
│   ├── task.md                 # Task tracker
│   ├── dev_log.md              # Decisions + technical notes
│   └── implementation_plan.md  # This file
│
├── .gitignore
└── README.md
```

## WebSocket Protocol

```
CLIENT → SERVER:
  user_message      { content, working_directory }
  approval_response { approved: bool }
  cancel            {}

SERVER → CLIENT:
  thinking          { content }
  assistant_chunk   { content }          ← streamed text
  assistant_done    {}
  tool_call         { tool_name, arguments, step }
  tool_result       { tool_name, result, is_error, step }
  approval_request  { request_id, command, working_directory }
  file_changed      { path, action }
  error             { content }
```

## Phase Roadmap

### Phase 1: Core MVP ✅ BUILT
Everything listed in the architecture above — functional agent loop + full UI.

### Phase 2: Sandbox + Persistence (Next)
| Feature | Implementation |
|---------|---------------|
| Docker sandbox | `docker run` per session, mount working dir as volume, exec commands inside |
| Conversation persistence | SQLite via `aiosqlite`, save/load conversation history |
| Web search tool | DuckDuckGo API (free, no key needed) |
| Auto-refresh file tree | `watchfiles` library, push `file_changed` events |
| Settings panel | System prompt customization, model selection |

### Phase 3: Advanced
| Feature | Implementation |
|---------|---------------|
| Browser automation | Playwright inside Docker sandbox |
| Plugin system | Tool auto-discovery from `plugins/` directory |
| Multi-agent | Spawn sub-agent loops for parallel subtasks |
| Local models | Ollama provider (same `LLMProvider` interface) |
| Gemini 3.1 Pro | Swap model string in config |

## Running the Project

```bash
# Terminal 1 — Backend
cd backend
# First: paste your Gemini API key in .env
uv run uvicorn src.main:app --reload --port 8000

# Terminal 2 — Frontend
cd frontend
npx vite --port 5173
```

Open http://localhost:5173 → Connect a folder → Start chatting.

## Security Model

| Layer | Protection |
|-------|-----------|
| Folder scoping | All file paths resolved relative to user-chosen folder, path traversal blocked |
| Shell approval | Every shell command requires explicit user click to approve |
| Shell cwd | Always locked to working directory |
| Docker (Phase 2) | Commands execute inside isolated container |
| Truncation | Large file reads (50K) and shell output (30K) capped |
| Max iterations | Agent loop capped at 25 iterations |
