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

Prompt	What it shows
"Fix the bugs in analytics.py and run it"	Debug + execute in Docker
"Who had the highest revenue in Q2 and what was their win rate?"	Multi-file analysis
"Find all 500 errors in the logs — which endpoint is broken?"	Log parsing
"Write a summary report comparing Q1 vs Q2 performance"	File creation
"Who is on a performance improvement plan?"	Natural language over docs
"Calculate total MRR and how far we are from Q3 target"	JSON + math
