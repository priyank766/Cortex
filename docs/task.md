# Cortex — Master Task Tracker

> **Project**: Cortex — Open-source LLM Agent Workspace with Sandboxed Execution
> **Started**: 2026-03-02
> **Stack**: Python/FastAPI + React/Vite + Gemini API

---

## Phase 0: Planning & Setup ✅
- [x] Research Claude Cowork UI/features
- [x] Research competing frameworks (Open Interpreter, OpenDevin)
- [x] Write detailed implementation plan
- [x] Get user approval — Name: **Cortex**, UI: Professional warm-neutral theme
- [x] Initialize project structure (monorepo: `backend/` + `frontend/`)
- [x] Setup backend (FastAPI + uv) — all deps installed
- [x] Setup frontend (React + Vite) — all deps installed
- [x] Create `.env` with Gemini API key placeholder
- [x] Create project docs directory

## Phase 1: Core Agent Loop + UI (MVP) — IN PROGRESS
- [x] Pydantic schemas (`models/schemas.py`)
- [x] Tool base class + registry (`tools/base.py`)
- [x] File tools: `file_read`, `file_write`, `file_list`, `file_search` (`tools/file_tools.py`)
- [x] Shell execution tool with mandatory approval (`tools/shell_tool.py`)
- [x] Gemini LLM provider with tool calling + streaming (`llm/provider.py`)
- [x] Agent context / conversation history manager (`agent/context.py`)
- [x] ReAct agent loop with approval flow (`agent/loop.py`)
- [x] FastAPI main app — REST + WebSocket (`main.py`)
- [x] WebSocket hook with full event handling (`hooks/useWebSocket.js`)
- [x] REST API utilities (`utils/api.js`)
- [x] CSS design system — professional warm-neutral dark theme (`index.css`)
- [x] 3-panel layout: file tree | chat | progress + artifacts (`App.jsx`)
- [x] Chat with markdown rendering + streaming cursor
- [x] Tool call/result cards with status badges
- [x] Thinking indicator
- [x] Command approval modal (safety)
- [x] Folder selector + connection flow
- [x] File tree sidebar
- [x] Task progress sidebar
- [x] Artifacts pane (changed files list + click to preview)
- [x] File preview modal
- [x] SVG icons throughout (no emojis)
- [x] Frontend builds cleanly (0 errors)
- [x] Both servers run successfully
- [x] User testing with real Gemini API key
- [x] Fix Gemini model name (`gemini-2.0-flash`)
- [x] Fix `thought_signature` API requirement (preserve raw_parts)
- [x] Folder browser modal (navigate drives/folders, breadcrumbs, select)
- [x] **Full agent loop verified working end-to-end** ✅
- [ ] Iterate on UI based on feedback

## Phase 2: Sandbox + Security + Polish ✅
- [x] Docker-based sandbox (run shell commands inside container)
- [x] Folder-scoped file access enforcement (backend guard via _validate_path)
- [x] Conversation persistence (SQLite)
- [x] File tree with real-time updates (watchdog)
- [x] Web search tool (DuckDuckGo)
- [x] Settings / instructions panel (model, custom instructions, max iterations, auto-approve)
- [x] Conversation history sidebar
- [x] Clickable hint chips (empty state suggestions auto-send)

## Phase 2 UX Polish ✅
- [x] `cortex-sandbox:latest` Docker image — pre-installs pandas, numpy, python-docx, requests, beautifulsoup4, openpyxl, gitpython, etc.
- [x] Pre-warm container — Docker container starts in background when folder connects
- [x] Auto-approve in sandbox — no approval dialog when Docker is active
- [x] Collapsible ThinkingBlock — all tool calls grouped into single expandable row
- [x] Sandbox status bar — slide-in log line below chat header on each shell call (6s auto-dismiss)
- [x] Docker startup log — visible in backend terminal at boot
- [x] Smart folder browser — opens at Co-Work parent dir by default
- [x] Fixed Windows asyncio crash — `asyncio.to_thread(subprocess.run)` in sandbox module
- [x] TEST demo workspace — AcmeCorp dataset with vesting/equity data, Q1/Q2 sales, logs
- [x] test.txt — 10 demo prompts (6 file-creation, 4 analysis)
- [x] **ThinkingBlock scrollable** — `max-height: 320px` + `overflow-y: auto` on expanded body
- [x] **System prompt rewrite** — complete overhaul with tool decision tree, good vs bad examples, output formatting rules, anti-hallucination guards
- [x] **Web search hallucination fix** — LLM no longer searches web for local file data
- [x] **Docker container reuse** — containers persist across sessions (no `--rm`), `reset_container()` cleans temp/cache on disconnect, `docker start` restarts stopped containers (~1s vs ~5s recreate)
- [x] **Docker lifecycle** — shutdown hook stops all containers, disconnect resets (not destroys), restart is instant

## Next Session
- [ ] Test all demo prompts end-to-end with Docker sandbox
- [ ] Record demo video using TEST workspace

## Phase 3: Polish for Demo ✨
- [x] Code syntax highlighting in tool results + assistant code blocks (react-syntax-highlighter/oneDark)
- [x] Inline CSV/table viewer — auto-detects CSV in tool results, renders as styled HTML table
- [x] Diff view for file changes — before/after with green/red inline diff when agent modifies existing files

## Future Ideas
- See `docs/ideas.md` for full backlog (MCP, agent presets, collab mode, etc.)
