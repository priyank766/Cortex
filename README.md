# Cortex

An open-source LLM agent workspace with sandboxed execution. Give an AI agent access to your files, let it run commands, and watch it work — all from a beautiful web interface.

**Powered by Gemini API | Built with React + FastAPI**

## Features

- 🤖 **Agent Loop** — ReAct pattern: plan, act, observe, repeat
- 📁 **File Operations** — Read, write, search, organize files in a scoped folder
- 💻 **Shell Execution** — Run commands with approval-based safety
- 🔒 **Sandboxed** — Folder-scoped access, Docker isolation (Phase 2)
- 🎨 **Rich UI** — Streaming chat, thinking indicators, file previews, task progress
- 🔌 **Extensible** — Plugin-ready tool system

## Quick Start

### Backend
```bash
cd backend
uv sync
# Add your Gemini API key to .env
uv run uvicorn src.main:app --reload --port 8000
```

### Frontend
```bash
cd frontend
npm install
npm run dev
```

## Architecture

```
Frontend (React + Vite)  ←→  WebSocket  ←→  Backend (FastAPI)
                                              ├── Agent Loop (ReAct)
                                              ├── Tool Registry
                                              ├── LLM Provider (Gemini)
                                              └── Sandbox Manager
```

## License

MIT
