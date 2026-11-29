# Sakha

Voice-enabled AI desktop companion with customizable personas. Meet Ved.

Ved lives on your desktop, greets you when your laptop starts, and helps you plan study
sessions, follow your schedule and stay on track, by voice. Local-first: your data stays on
your machine, and you bring your own LLM API key.

> Status: early development (step 1 of the MVP: app skeleton).

## Architecture

```
Electron + TypeScript (app/)  <-- WebSocket on 127.0.0.1, token-authenticated -->  Python + FastAPI (backend/)
  avatar, chat UI, settings                                                          persona, LLM, voice, memory, modules
```

- The Electron main process picks a free loopback port, generates a random token and starts the
  Python backend with both. The renderer must present the token in its first message.
- The backend only binds to `127.0.0.1`, checks the `Origin` header and allows one client.

## Requirements

- Node.js 22+
- Python 3.11+
- Windows 10/11 (Linux and macOS come later)

## Getting started

```bash
# 1. Backend
cd backend
python -m venv .venv
# Windows
.venv\Scripts\python -m pip install -e ".[dev]"
# Linux/macOS
.venv/bin/python -m pip install -e ".[dev]"

# 2. App
cd ../app
npm install
npm run dev
```

`npm run dev` starts the Electron app, which starts the backend from `backend/.venv`
automatically. Set `VED_PYTHON` to use a different interpreter.

## Checks

```bash
# backend/
ruff check . && black --check . && pytest

# app/
npm run lint && npm run typecheck && npm test
```

## Repository layout

```
app/        Electron + TypeScript frontend
  src/main/       main process: window, spawns backend
  src/preload/    minimal bridge exposed to the renderer
  src/renderer/   UI: chat overlay, WebSocket client (ws/)
backend/    Python backend
  ved/            server.py (WebSocket), protocol.py (message schemas), config.py
  tests/
```

## Licence

[MIT](LICENSE)
