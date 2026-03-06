# Cortex — Dev Log

> Memory + decision log for development context. Updated as we build.

---

## 2026-03-02 — Day 0: Full Project Scaffold Built

### Decisions Made
| Decision | Choice | Reasoning |
|----------|--------|-----------|
| Project name | **Cortex** | Clean, professional, implies intelligence |
| LLM | Gemini API (`gemini-2.0-flash`) | Free tier, good tool calling, upgrade path to 3.1 Pro |
| Frontend | React + Vite | Fast dev, familiar, good ecosystem |
| Backend | Python + FastAPI + uv | Async-native, perfect for WebSockets, AI ecosystem |
| Theme | Warm-neutral dark (amber accent `#d9aa5a`) | User wanted professional, not typical AI purple/blue |
| Icons | Inline SVG components | No emojis, no icon library deps, clean look |
| Safety | Folder-scoped access + command approval | Shell commands always require user click to approve |

### What Was Built
**Backend (8 files)**:
- `main.py` — FastAPI + WebSocket + REST (folder browse, file preview)
- `llm/provider.py` — Gemini integration (tool calling + streaming)
- `agent/loop.py` — ReAct agent engine (plan→act→observe→repeat)
- `agent/context.py` — Conversation history + step tracking
- `tools/base.py` — Tool base class + registry
- `tools/file_tools.py` — file_read, file_write, file_list, file_search
- `tools/shell_tool.py` — Shell exec with mandatory approval
- `models/schemas.py` — All Pydantic models / API contracts

**Frontend (4 files)**:
- `App.jsx` — Complete 3-panel UI (file tree | chat | progress)
- `index.css` — Full design system (1100+ lines)
- `hooks/useWebSocket.js` — WebSocket with all agent events
- `utils/api.js` — REST API helpers

### Security Architecture
```
User selects folder in frontend
        ↓
Frontend sends folder path via WebSocket with every message
        ↓
Backend validates folder exists, sets as working_directory
        ↓
All file tools resolve paths relative to working_directory
Path traversal check: resolved path MUST start with working_directory
        ↓
Shell commands: ALWAYS require explicit user approval click
Shell cwd is ALWAYS set to working_directory
```

### Technical Notes
- Agent loop max iterations: 25 (prevents infinite loops)
- Shell command timeout: 30s
- File read truncation: 50,000 chars
- Shell output truncation: 30,000 chars
- WebSocket auto-reconnect: 2s delay
- Tool results truncated to 5,000 chars in WebSocket messages

### Known Limitations (Honest)
1. No conversation persistence yet — refresh = lose history
2. No Docker sandbox yet — shell commands run directly on host (but with approval)
3. Gemini Flash may hallucinate tool arguments or call wrong tools
4. No auth — anyone on localhost can access
5. File tree doesn't auto-refresh (only refreshes on agent file changes)

### Next Steps
1. ~~User tests with real Gemini API key~~ ✅ DONE
2. ~~Fix any issues from testing~~ ✅ DONE
3. Begin Phase 2: Docker sandbox + conversation persistence

---

## 2026-03-02 Evening — First Successful Agent Run!

### Bugs Fixed
1. **Model name invalid** — `gemini-3.0-flash-preview` doesn't exist → changed to `gemini-2.0-flash`
2. **thought_signature error** — Gemini API now requires `thought_signature` in function call parts. Fixed by preserving `raw_parts` from model responses and replaying them in conversation history.
3. **Folder input UX** — Replaced manual text input with a folder browser modal (drives list, folder navigation, breadcrumbs, Go Up, manual path fallback)

---

## 2026-03-04 — Session 2: Docker + UX Polish

### Key Fixes
1. **Windows asyncio crash** — `asyncio.create_subprocess_exec` throws `NotImplementedError` on Windows SelectorEventLoop. Replaced with `asyncio.to_thread(subprocess.run)` in `sandbox/__init__.py`
2. **Folder browser** — opens at Co-Work parent dir instead of stale localStorage path
3. **Docker pre-warm** — container starts in background on folder connect

### System Prompt Rewrite
Complete overhaul of `provider.py` system prompt:
- Tool decision tree (when to use each tool)
- Good vs bad examples (MRR, equity, log parsing)
- Rules: no web_search for local data, no scripts for data analysis
- **Result**: agent went from 16 iterations + 8 web searches → 6 iterations + 0 web searches

### Docker Container Reuse
- Removed `--rm` flag — containers persist across sessions
- `reset_container()` cleans temp/cache on disconnect (not destroy)
- `docker start` restarts stopped containers (~1s vs ~5s recreate)
- Shutdown hook stops all containers on server exit

---

## 2026-03-05 — Session 3: Phase 3 Visual Features

### Completed
1. **Code syntax highlighting** — `react-syntax-highlighter` + oneDark theme for both assistant code blocks and tool result content (auto-detects language from file extension)
2. **Inline CSV table viewer** — auto-detects CSV in tool results, renders as styled HTML table with sticky headers, alternating rows, hover effects
3. **ThinkingBlock scrollable** — `max-height: 320px` + `overflow-y: auto`

### Test Result
Equity summary prompt: 6 iterations, 0 web searches, correct table output. One LLM math error in CSV (Darius King: 57,600 instead of 576,000) — markdown table was correct.

### Remaining
- [ ] Diff view for file changes (before/after when agent modifies a file)
