# Todo-AI — Commands Reference

## Quick Start (run in order)

```powershell
# 1. Install dependencies
pip install -r requirements.txt

# 2. Create .env from template
copy .env.example .env
# Then fill in SLACK_BOT_TOKEN, SLACK_SIGNING_SECRET, etc.

# 3. Create database
psql -U postgres -h localhost -c "CREATE DATABASE todoai;"

# 4. Run migrations
python -m alembic upgrade head

# 5. Start backend (Terminal 1)
python -m uvicorn app.main:app --reload

# 6. Start dashboard (Terminal 2)
python -m streamlit run dashboard/app.py

# 7. Expose backend publicly for Slack (Terminal 3)
ngrok http 8000
```

---

## Backend Server

| Command | Description |
|---------|-------------|
| `python -m uvicorn app.main:app --reload` | Start FastAPI with hot reload (development) |
| `python -m uvicorn app.main:app` | Start FastAPI without hot reload (production) |

- API base: http://localhost:8000
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc
- Health check: http://localhost:8000/health

---

## Dashboard

| Command | Description |
|---------|-------------|
| `python -m streamlit run dashboard/app.py` | Start Streamlit UI |

- URL: http://localhost:8501

---

## Database Migrations (Alembic)

| Command | Description |
|---------|-------------|
| `python -m alembic upgrade head` | Apply all pending migrations |
| `python -m alembic downgrade base` | Rollback all migrations |
| `python -m alembic revision --autogenerate -m "description"` | Generate new migration from model changes |
| `python -m alembic history` | Show full migration history |
| `python -m alembic current` | Show current applied version |

---

## One-Time Setup

| Command | Description |
|---------|-------------|
| `python scripts/generate_gmail_token.py` | OAuth2 login for Gmail — saves `token.json` |

Run this once after setting `GMAIL_CLIENT_ID` and `GMAIL_CLIENT_SECRET` in `.env`.

---

## API Endpoints

### Health
```
GET  /health                                → Server + DB status
GET  /api/v1/integrations/status           → Slack/Gmail config status
```

### Tasks
```
GET   /api/v1/tasks                        → List tasks (?channel=slack|gmail|verbal, ?status=PENDING|DONE)
GET   /api/v1/tasks/{id}                   → Get single task
GET   /api/v1/tasks/stats                  → Count totals (total, pending, done)
PATCH /api/v1/tasks/{id}                   → Update task fields (status, priority, assigned_to, deadline)
```

### Raw Messages
```
GET  /api/v1/messages                      → List messages (?channel=..., ?processed=true|false, ?limit=50)
GET  /api/v1/messages/{id}                 → Get single message
POST /api/v1/messages/{id}/reprocess       → Re-run AI extraction on stored message
```

### Slack
```
POST /api/v1/webhooks/slack                → Slack Event API webhook (auto-called by Slack)
```

### Gmail
```
POST /api/v1/integrations/gmail/sync       → Manually trigger Gmail poll (auto-runs every 5 min)
```

### Audio / Verbal
```
POST /api/v1/audio/upload-audio            → Upload audio file for transcription
```

Example:
```bash
curl -X POST http://localhost:8000/api/v1/audio/upload-audio \
  -F "file=@recording.mp3"
```

Supported formats: `.mp3`, `.wav`, `.m4a`, `.mp4`, `.webm`, `.mpeg` (max 25 MB)

---

## Slack Setup

1. Create app at https://api.slack.com/apps
2. Add Bot Token Scope: `channels:history`
3. Install app to workspace → copy **Bot User OAuth Token** (`xoxb-...`) → `SLACK_BOT_TOKEN` in `.env`
4. Copy **Signing Secret** from Basic Information → `SLACK_SIGNING_SECRET` in `.env`
5. Run ngrok: `ngrok http 8000`
6. In Slack app → Event Subscriptions → Request URL:
   ```
   https://YOUR-NGROK-URL/api/v1/webhooks/slack
   ```
7. Subscribe to bot event: `message.channels`
8. Add bot to a Slack channel via channel Integrations tab

---

## Gmail Setup

1. Create OAuth credentials at Google Cloud Console
2. Add `GMAIL_CLIENT_ID` and `GMAIL_CLIENT_SECRET` to `.env`
3. Run: `python scripts/generate_gmail_token.py`
4. Complete browser login — `token.json` is saved to project root
5. Gmail polls automatically every 5 minutes (configurable via `GMAIL_POLL_INTERVAL_MINUTES`)

---

## Environment Variables (.env)

| Variable | Description | Required |
|----------|-------------|----------|
| `DATABASE_URL` | Async PostgreSQL — `postgresql+asyncpg://user:pass@host/db` | Yes |
| `DATABASE_SYNC_URL` | Sync PostgreSQL for Alembic — `postgresql+psycopg2://...` | Yes |
| `ENVIRONMENT` | `development` or `production` | Yes |
| `SECRET_KEY` | App secret key | Yes |
| `SLACK_BOT_TOKEN` | `xoxb-...` token from Slack | For Slack |
| `SLACK_SIGNING_SECRET` | Signing secret from Slack Basic Info | For Slack |
| `GMAIL_CLIENT_ID` | Google OAuth2 client ID | For Gmail |
| `GMAIL_CLIENT_SECRET` | Google OAuth2 client secret | For Gmail |
| `GMAIL_POLL_INTERVAL_MINUTES` | Gmail polling interval (default: 5) | No |
| `MAX_AUDIO_SIZE_MB` | Max audio upload size (default: 25) | No |
| `OPENAI_API_KEY` | For Whisper transcription (mock used if empty) | No |

---

## Troubleshooting

```powershell
# Check what's running on port 8000
netstat -ano | findstr :8000

# Kill process by PID
taskkill /PID <pid> /F

# Test database connection
psql -U postgres -h localhost -c "SELECT 1"

# Check current migration state
python -m alembic current
```

---

## Background Jobs (automatic)

| Job | Frequency | Trigger |
|-----|-----------|---------|
| Gmail polling | Every 5 min | APScheduler (starts with backend) |
| Slack messages | Real-time | Slack Event API → webhook |
| Audio transcription | On demand | POST /api/v1/audio/upload-audio |
