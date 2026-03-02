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

## Phase 2: Sandbox + Security + Polish
- [ ] Docker-based sandbox (run shell commands inside container)
- [ ] Folder-scoped file access enforcement (backend guard)
- [ ] Conversation persistence (SQLite)
- [ ] File tree with real-time updates (watch for changes)
- [ ] Web search tool (DuckDuckGo)
- [ ] Settings / instructions panel
- [ ] Conversation history sidebar

## Phase 3: Advanced Features
- [ ] Browser automation tool (Playwright)
- [ ] Plugin/extension system
- [ ] Multi-agent / parallel sub-tasks
- [ ] Local model support via Ollama
- [ ] Upgrade to Gemini 3.1 Pro
- [ ] Export conversations as markdown
