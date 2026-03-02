# Cortex — Ideas & Future Features

> My running list of ideas, improvements, and things I'd want if I were using this product.
> Updated as I think of new things. — Cortex Dev Brain

---

## High-Impact Ideas (Worth Building Soon)

### 1. Clickable Hint Chips → Auto-Send
The empty state shows hint chips like "Organize files by type" — they should be clickable and auto-send that message. Small change, big UX improvement.

### 2. Code Syntax Highlighting in Tool Results
When `file_read` returns code, render it with syntax highlighting (we already have `react-syntax-highlighter` installed). Detect language from file extension.

### 3. Drag & Drop Folder Selection
Instead of typing a path, let users drag a folder onto the sidebar. Use the HTML5 Drag & Drop API + `webkitGetAsEntry()` to get the folder path. Much more intuitive.

### 4. Inline CSV/Table Viewer
When the agent creates a CSV, parse it and show an interactive table right in the chat. Use a simple `<table>` renderer — no heavy deps needed. The user specifically asked for this.

### 5. Agent "Thinking" Panel
Instead of just dots, show a collapsible panel with the agent's internal thinking — what tools it's considering, what plan it made. Feed the reasoning from the LLM response into a dedicated UI area. Makes it feel intelligent, not just a spinner.

### 6. Command History + Re-run
Keep a history of all shell commands the agent ran. Let users re-run or copy them. Useful for learning what the agent did.

### 7. Diff View for File Changes
When the agent modifies a file, show a before/after diff instead of just "file written." Use a simple diff algorithm or `diff-match-patch` library.

---

## Medium Priority (Phase 2-3)

### 8. System Prompt Customization
Let users add custom instructions: "Always use TypeScript", "Don't delete files without asking", "Prefer Python 3.12." Store in localStorage + send with every request.

### 9. Dark/Light Theme Toggle
Some people work in bright rooms. The warm-neutral palette works great in both — just invert the scales.

### 10. File Watcher for Real-Time Tree Updates
Use `watchfiles` on the backend to detect file changes outside the agent (e.g., user edits a file manually). Push `file_changed` events to keep the tree in sync.

### 11. Conversation Export
Export conversation as Markdown. Each message, tool call, and result formatted cleanly. Useful for sharing results or documentation.

### 12. Pinned Tools / Quick Actions
Sidebar buttons for common actions: "List files", "Run script", "Search codebase." One-click shortcuts instead of typing every time.

### 13. Image Support
If the working directory has images (PNG, JPG, SVG), show thumbnails in the file tree and preview them in the artifacts pane. Gemini supports multimodal — we could even let the agent analyze screenshots.

### 14. Multiple Working Directories
Support connecting to multiple folders simultaneously. Each gets its own context. Useful for projects with separate frontend/backend dirs.

---

## Ambitious Ideas (Phase 3+)

### 15. Agent Marketplace / Presets
Pre-built "agent personas" with specialized system prompts:
- **Code Reviewer** — analyze code quality, find bugs
- **File Organizer** — sort and rename files
- **Data Analyst** — process CSVs, generate charts
- **DevOps Helper** — check Docker, run deploys

### 16. MCP (Model Context Protocol) Support
Implement MCP client so Cortex can connect to any MCP server — databases, APIs, Slack, GitHub. This would make it a true platform.

### 17. Collaborative Mode
Two users can connect to the same agent session via WebSocket. One gives instructions, both see results. Good for pair programming or demos.

### 18. Scheduled Tasks
"Every morning at 9am, summarize yesterday's git commits." Run the agent on a cron schedule. Store results for later review.

### 19. Resource Usage Dashboard
Show token usage, API costs, execution time per tool. Helps users understand what's expensive and optimize their prompts.

### 20. Undo / Rollback
Before any file write, create a backup. Let users undo the last N agent actions. Critical for trust — "the agent messed up my files" is a real fear.

---

## Tech Debt to Address
- [ ] Error handling in WebSocket — reconnection doesn't restore conversation state
- [ ] No input validation on folder path (could try to mount system dirs)
- [ ] Frontend has everything in one `App.jsx` — should split into proper components once stable
- [ ] No tests yet — need at least tool unit tests and agent loop integration tests
- [ ] Gemini model string hardcoded — should be selectable from frontend settings
