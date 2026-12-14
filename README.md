# My Python Project (`roombooking_agent`)

This project uses **[uv](https://github.com/astral-sh/uv)** as a package and virtual environment manager. `uv` is an extremely fast Python project manager written in Rust, designed to replace tools like `pip`, `pip-tools`, `poetry`, `pipenv`, and `virtualenv`.

---

## Why `uv`? Key Advantages

- **Extremely fast performance:** 10x to 100x faster than `pip` or `poetry`.
- **Integrated management:** Handles Python versions, virtual environments, and dependencies from `pyproject.toml`.
- **Deterministic locking (`uv.lock`):** Generates fast and universal lock files to ensure exact reproducibility.
- **Space efficiency:** Uses a global deduplicated cache to avoid duplicating packages on disk.

---

## Project Initialization

### 1. Install `uv`

If you don't have it installed yet:

```bash
# macOS/Linux:
curl -LsSf [https://astral.sh/uv/install.sh](https://astral.sh/uv/install.sh) | sh

# Windows (PowerShell):
powershell -c "irm [https://astral.sh/uv/install.ps1](https://astral.sh/uv/install.ps1) | iex"

## 2. Initialize the project

```bash
#Wherever operating system you are on, run the following command to initialize the project
uv sync

## To set up the project, a .env file must be created:

```python
# ── LLM ──
LLM_MODEL_IN_GROP=openai/gpt-oss-20b
LLM_MODEL_URL=https://api.groq.com/openai/v1
LLM_MODEL_TEMPERATURE=0.0
LLM_MODEL_PROVIDER=GROQ
LLM_MODEL_API_KEY=your_api_key_here

DB_ENGINE=sqlite
SQLITE_DB_PATH=utils/database/call_agent_ai_sqlite.db

BACKEND_CORS_ORIGINS="*"

PROJECT_NAME=Call_Agent_AI
API_STR=/api

ROOT_PATH=/call_agent_ai

SSL_ENABLED=false


PYTHONPATH=.


APP_NAME=call_agent_ai
APP_ENV=production
LOG_ENABLED=true
LOG_STDOUT=false
LOG_DIR=./logs
LOG_PRIMARY_DIR=/var/log/call_agent_ai

# DHARMA — Agenda de producción

## Terminal interface

Run `uv run python main.py` to start the application. The terminal displays a custom
pixel-art assistant, masks the password during sign-in, and shows user and assistant
messages in Markdown panels. A spinner appears while the assistant processes a request.
Type `exit` or `quit` to end the conversation.

**Username:** `User One`
**Password:** `User1Pass!`

```text
╭────────────────────────────────────╮
│        DHARMA · AGENDA DE PRODUCCIÓN│
╰────────────────────────────────────╯
Usuario: User One
Contraseña: ********

You: Consulta disponibilidad para Canto el 2026-09-03
SECRETARÍA DHARMA: Estos son los horarios disponibles para Canto...

You: Agendar una cita para producción musical, 4 personas, 12:00 a 13:00
SECRETARÍA DHARMA: ¿Cuál es el nombre o objetivo del proyecto?
```

The assistant replies in the language used by the user and follows an explicit
language request until the user asks to change it.

## Web interface

Start the browser-based interface with:

```bash
uv run python server.py
```

The server reads `SERVER_HOST` and `SERVER_PORT` from `.env` (defaults: `localhost`
and `5030`). Then open `http://localhost:5030`. The web app uses the same scheduling
agent and authentication as the terminal version. Its responsive interface uses the
DHARMA editorial palette (#F4F4F6, #0D0D0F, and #E6192E), architectural details,
and a dedicated stylesheet in
[web/styles.css](./web/styles.css). It includes quick prompts, conversation history,
and a pixel-art assistant. The server binds to localhost by default; do not expose
this demo server directly to a public network.

The assistant can identify a cancellation target by booking ID or meeting title.
If the title is ambiguous, it asks for clarification; it always asks for explicit
confirmation before canceling. Listing bookings or changing the request does not
confirm a cancellation.

## Desktop application

The Electron desktop app opens the same web interface in its own window and
starts the FastAPI server automatically. Install Node.js/npm and `uv`, then run:

```bash
uv sync
npm --prefix desktop install
npm --prefix desktop start
```

The desktop app uses the `SERVER_HOST` and `SERVER_PORT` values from `.env` (or
their defaults, `localhost:5030`). Closing the desktop app stops the server it
started. If a matching local server is already running, the app reuses it and
leaves it running when the app closes. The native window frame provides the
standard minimize, maximize, and close controls.