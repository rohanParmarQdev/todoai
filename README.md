# AI Task Intelligence System — POC

Automatically extracts actionable tasks from Slack, Gmail, and verbal conversations using AI.

---

## What Was Built

```
d:/Todo-AI/
├── app/
│   ├── main.py                      # FastAPI app entry point
│   ├── config.py                    # All settings via .env
│   ├── database.py                  # Async PostgreSQL connection
│   ├── models/
│   │   ├── message.py               # Raw messages table (Slack/Gmail/verbal)
│   │   └── task.py                  # Tasks table (AI extracted)
│   ├── schemas/
│   │   ├── task.py                  # AIExtractedTask contract + CRUD schemas
│   │   ├── message.py               # MessageRead schema
│   │   └── webhook.py               # Slack event schemas
│   ├── routes/
│   │   ├── health.py                # GET /health
│   │   ├── webhooks.py              # POST /api/v1/webhooks/slack
│   │   ├── tasks.py                 # GET/PATCH /api/v1/tasks
│   │   ├── messages.py              # GET /api/v1/messages + reprocess
│   │   ├── integrations.py          # Gmail sync + status
│   │   └── audio.py                 # POST /api/v1/audio/upload-audio
│   ├── services/
│   │   ├── slack_service.py         # Slack signature verify + text parse
│   │   ├── gmail_service.py         # OAuth2 + email polling
│   │   ├── message_service.py       # Save messages with dedup
│   │   ├── pipeline_service.py      # AI extraction pipeline
│   │   └── transcription_service.py # Whisper audio transcription
│   ├── ai/
│   │   ├── base.py                  # Interface contract (AI team implements)
│   │   └── extractor.py             # Stub → AI team replaces this
│   └── utils/
│       └── logger.py                # Structured logging
├── dashboard/
│   ├── app.py                       # Streamlit dashboard
│   └── api_client.py                # HTTP client for FastAPI
├── alembic/                         # DB migrations
├── scripts/
│   └── generate_gmail_token.py      # One-time Gmail OAuth setup
├── uploads/                         # Audio files saved here
├── .env                             # Secrets (never commit)
├── .env.example                     # Template for .env
└── requirements.txt
```

---

## System Flow

```
Slack message  ──(webhook)──────────►┐
Gmail email    ──(polling 5min)──────►│  FastAPI
Audio file     ──(upload)────────────►│  saves to messages table
                                      │  runs pipeline in background
                                      ▼
                              AI Extractor (app/ai/extractor.py)
                              [stub until AI team delivers model]
                                      │
                                      ▼
                              tasks table in PostgreSQL
                                      │
                                      ▼
                              Streamlit Dashboard
                              (list, filter, mark done)
```

---

## Prerequisites

| Requirement | Version | Check |
|---|---|---|
| Python | 3.11+ | `python --version` |
| PostgreSQL | 15+ | `psql --version` |
| ngrok (for Slack) | any | `ngrok --version` |

---

## Setup (Step by Step)

### Step 1 — Install dependencies

```powershell
cd d:\Todo-AI
pip install -r requirements.txt
```

### Step 2 — Create the database

```powershell
# Open psql (replace 'postgres' with your PG password if different)
psql -U postgres -h localhost

# Inside psql:
CREATE DATABASE todoai;
\q
```

### Step 3 — Configure environment

```powershell
# Copy the template
copy .env.example .env
```

Open `.env` and set at minimum:
```env
DATABASE_URL=postgresql+asyncpg://postgres:YOUR_PG_PASSWORD@localhost:5432/todoai
DATABASE_SYNC_URL=postgresql+psycopg2://postgres:YOUR_PG_PASSWORD@localhost:5432/todoai
```

### Step 4 — Run database migrations

```powershell
python -m alembic upgrade head
```

Expected output:
```
Running upgrade  -> fb1d563f6439, initial_schema
Running upgrade fb1d563f6439 -> f9cece9fe69a, add_content_hash_to_tasks
```

### Step 5 — Start the backend

```powershell
python -m uvicorn app.main:app --reload
```

Expected output:
```
INFO: Starting AI Task Intelligence System [development]
INFO: Application startup complete.
INFO: Uvicorn running on http://127.0.0.1:8000
```

Verify: open http://localhost:8000/health → should return `{"status":"ok","database":"connected",...}`

### Step 6 — Start the dashboard (new terminal)

```powershell
cd d:\Todo-AI
python -m streamlit run dashboard/app.py
```

Opens at http://localhost:8501

---

## Channel Setup

### Slack

1. Go to https://api.slack.com/apps → Create New App → From Scratch
2. Under **Event Subscriptions** → Enable Events
3. Install ngrok: `ngrok http 8000`
4. Set Request URL to: `https://YOUR-NGROK-URL/api/v1/webhooks/slack`
5. Subscribe to bot event: `message.channels`
6. Under **OAuth & Permissions** → Bot Token Scopes → add `channels:history`
7. Install app to workspace
8. Copy values to `.env`:
   ```env
   SLACK_SIGNING_SECRET=your-signing-secret   # Settings > Basic Information
   SLACK_BOT_TOKEN=xoxb-your-bot-token        # OAuth & Permissions
   ```
9. Add the bot to a Slack channel, send a message → it will appear in Messages tab

> **Note:** ngrok URL changes every session. Update the Slack Request URL each time you restart ngrok.

---

### Gmail

1. Go to https://console.cloud.google.com → New Project
2. Enable **Gmail API**
3. OAuth Consent Screen → External → add your email as test user → scope: `gmail.readonly`
4. Credentials → Create OAuth 2.0 Client ID → **Desktop app** type
5. Download JSON → save as `d:\Todo-AI\credentials.json`
6. Copy values to `.env`:
   ```env
   GMAIL_CLIENT_ID=your-client-id.apps.googleusercontent.com
   GMAIL_CLIENT_SECRET=your-client-secret
   ```
7. Run the one-time token generator:
   ```powershell
   python scripts/generate_gmail_token.py
   ```
   This opens your browser → sign in → `token.json` is created automatically

8. Trigger a manual sync to test:
   ```
   POST http://localhost:8000/api/v1/integrations/gmail/sync
   ```
   Or click **Sync Gmail Now** in the dashboard sidebar.

---

### Audio / Verbal (optional)

Either set your OpenAI API key for real transcription:
```env
OPENAI_API_KEY=sk-your-key-here
```

Or leave it empty — a **mock transcript** is returned so you can test the pipeline without an API key.

Upload an audio file:
```powershell
curl -X POST http://localhost:8000/api/v1/audio/upload-audio \
  -F "file=@your_audio.mp3"
```

Supported formats: `.mp3`, `.wav`, `.m4a`, `.mp4`, `.webm`, `.mpeg`

---

## API Reference

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/health` | Server + DB status |
| GET | `/api/v1/tasks` | List tasks (filter: `?channel=slack&status=PENDING`) |
| GET | `/api/v1/tasks/stats` | Count by status |
| PATCH | `/api/v1/tasks/{id}` | Update status / priority |
| GET | `/api/v1/messages` | Raw messages (audit log) |
| POST | `/api/v1/messages/{id}/reprocess` | Re-run AI on stored message |
| POST | `/api/v1/webhooks/slack` | Slack Event API webhook |
| GET | `/api/v1/integrations/status` | Integration configuration status |
| POST | `/api/v1/integrations/gmail/sync` | Trigger Gmail poll now |
| POST | `/api/v1/audio/upload-audio` | Upload audio for transcription |

Full interactive docs: http://localhost:8000/docs

---

## For the AI Team — Plugging In the Model

The only file you touch: [app/ai/extractor.py](app/ai/extractor.py)

Replace the body of `extract_tasks()`:

```python
class TaskExtractor(BaseTaskExtractor):
    async def extract_tasks(self, text: str) -> List[AIExtractedTask]:
        # YOUR MODEL GOES HERE
        # Input:  str — raw conversation text
        # Output: List[AIExtractedTask]
        ...
```

**Output schema (strict — no deviation):**
```python
AIExtractedTask(
    title="Send report by Friday",          # required
    description="Q4 financial summary",     # optional
    assigned_to="John",                     # optional
    deadline=datetime(2026, 3, 7),          # optional, datetime object
    priority="HIGH",                        # optional: LOW | MEDIUM | HIGH
    confidence_score=0.92,                  # required: 0.0 – 1.0
)
```

**After delivering the model — reprocess historical messages:**
```powershell
# Get all unprocessed messages
GET /api/v1/messages?processed=false

# Reprocess each one (tasks extracted retroactively, no re-fetching from Slack/Gmail)
POST /api/v1/messages/{id}/reprocess
```

---

## Running Everything (Daily)

```powershell
# Terminal 1 — Backend
cd d:\Todo-AI
python -m uvicorn app.main:app --reload

# Terminal 2 — Dashboard
cd d:\Todo-AI
python -m streamlit run dashboard/app.py

# Terminal 3 — ngrok (only needed for Slack)
ngrok http 8000
```

---

## Troubleshooting

| Problem | Fix |
|---|---|
| `WinError 10013` on port 8000 | `netstat -ano \| findstr :8000` → `taskkill /PID <pid> /F` |
| `token.json not found` | Run `python scripts/generate_gmail_token.py` |
| Dashboard shows "Cannot connect to backend" | Start uvicorn first, then Streamlit |
| Slack webhook returns 401 | `SLACK_SIGNING_SECRET` in `.env` is wrong or empty |
| Alembic migration fails | Check `DATABASE_SYNC_URL` uses `psycopg2`, not `asyncpg` |
