# LingoFlow

> AI-First Language Learning Platform — Production-Grade MVP

---

## Tech Stack

| Layer | Technology |
|---|---|
| Frontend | React 19 + Vite + TypeScript + Tailwind CSS + shadcn/ui |
| Backend | FastAPI + SQLAlchemy 2 + Alembic + Pydantic v2 |
| Database | PostgreSQL (Supabase) |
| Cache | Redis |
| AI | Pluggable provider interface (GPT OSS 120B, 20B, Qwen3, Llama, Compound) |
| Voice | Pluggable STT + TTS providers |
| Background Jobs | ARQ (async Redis queue) |
| Deployment | Vercel (FE) + Railway (BE) + Supabase (DB) + Cloudflare (CDN) |

---

## Quick Start (Development)

### Prerequisites

- Docker Desktop
- Node.js 22+
- Python 3.13+
- `uv` (Python package manager)

### 1. Clone and Configure

```bash
git clone https://github.com/your-org/lingoflow.git
cd lingoflow

# Configure backend environment
cp backend/.env.example backend/.env
# Edit backend/.env with your values (see Configuration section)
```

### 2. Install Dependencies

```bash
# Backend
cd backend
uv sync

# Frontend
cd ../frontend
npm install
```

### 3. Start Services

```bash
# From project root — starts PostgreSQL, Redis, API, Worker, Nginx
docker-compose up

# Or start just the infrastructure (run API locally for debugging)
docker-compose up postgres redis
cd backend
uv run uvicorn app.main:app --reload --port 8000
```

### 4. Run Migrations

```bash
cd backend
uv run alembic upgrade head
```

### 5. Start Frontend

```bash
cd frontend
npm run dev
# → http://localhost:5173
```

---

## Supabase Setup (New Project)

1. Go to [https://supabase.com](https://supabase.com) and create a new project
2. In Project Settings → Database, copy the **Connection String** (Session mode)
3. In Project Settings → API, copy the **Service Role Key**
4. Create storage buckets:
   - `avatars` (public)
   - `voice-cache` (public)  
   - `session-exports` (private)
5. Set these in `backend/.env`:
   ```
   DATABASE_URL=<connection-string>
   SUPABASE_URL=https://<project-ref>.supabase.co
   SUPABASE_SERVICE_KEY=<service-role-key>
   ```

---

## Configuration

All configuration is in `backend/.env`. See `backend/.env.example` for the full list.

**Minimum required for development:**

```bash
DATABASE_URL=postgresql+asyncpg://...
REDIS_URL=redis://localhost:6379/0
JWT_SECRET=<64-char random hex>
```

**AI providers (configure when ready):**

```bash
AI_PRIMARY_BASE_URL=https://your-gateway.com/v1
AI_PRIMARY_API_KEY=your_key
```

**Voice (set provider when ready):**

```bash
STT_PROVIDER=whisper    # or: assemblyai, google, stub
TTS_PROVIDER=elevenlabs # or: openai, google, azure, stub
```

Use `stub` providers during development — they return mock responses without API calls.

---

## Project Structure

```
lingoflow/
├── backend/app/
│   ├── api/v1/         # HTTP routers (presentation layer)
│   ├── domains/        # Business domains (auth, conversation, vocabulary...)
│   ├── ai/             # AI router, prompt builder, memory, streaming
│   ├── voice/          # STT, TTS, audio transcoding pipeline
│   ├── learning/       # SM-2, adaptive difficulty, XP engine
│   ├── events/         # Domain event bus + event definitions
│   ├── workers/        # ARQ background jobs
│   └── infrastructure/ # Database, Redis, Storage clients
├── frontend/src/
│   ├── pages/          # Route-level page components (lazy loaded)
│   ├── contexts/       # AuthContext (in-memory token)
│   ├── services/       # Axios API client + per-domain service calls
│   ├── types/          # TypeScript type definitions
│   └── routes/         # React Router with lazy loading + guards
├── docker/             # Dockerfiles + Nginx config
├── database/           # Schema reference SQL + seed data
└── .github/workflows/  # CI/CD pipelines
```

---

## Architecture Highlights

### Security
- **JWT in memory only** — access token never touches localStorage (XSS protection)
- **HttpOnly refresh cookie** — CSRF-protected via SameSite=Strict
- **bcrypt cost 12** for password hashing
- **Account lockout** after 5 failed logins
- **Security headers** configured in Nginx (CSP, HSTS, X-Frame-Options...)
- **`Permissions-Policy: microphone=(self)`** required for voice features

### AI System
- **Pluggable providers** — add a new model by implementing `BaseAIProvider`
- **Intelligent routing** — task type → provider mapping with fallback chains
- **Two-tier memory** — Redis for current session, PostgreSQL for long-term
- **Token budget** — daily limits enforced per subscription tier

### Scalability
- **Stateless API** — horizontal scaling via Railway replicas
- **Redis for shared state** — sessions never stored in process memory
- **PgBouncer** via Supabase pooled connection string at 10K+ users
- **Table partitioning** — `audit_logs` and `conversation_turns` partitioned by month

---

## Running Tests

```bash
cd backend
uv run pytest                      # All tests
uv run pytest tests/unit/          # Unit tests only (no DB needed)
uv run pytest -k test_sm2          # Specific test
uv run pytest --cov=app            # With coverage
```

---

## Deployment

### Railway (Backend)
1. Connect GitHub repo to Railway
2. Set root directory to `backend/`
3. Set Dockerfile path to `../docker/backend/Dockerfile`
4. Add all environment variables from `backend/.env.example`
5. Add Railway Redis add-on
6. Enable auto-deploy from `main` branch

### Vercel (Frontend)
1. Connect GitHub repo to Vercel
2. Set root directory to `frontend/`
3. Add `VITE_API_BASE_URL=https://api.lingoflow.app/api/v1`
4. Enable auto-deploy from `main` branch

---

## Development Roadmap

| Phase | Status | Description |
|---|---|---|
| 1 — Foundation | ✅ Complete | Monorepo, Docker, CI/CD |
| 2 — Auth & Users | 🔜 Next | Register, login, profile |
| 3 — Conversations | ⏳ Planned | Sessions, turns, SSE |
| 4 — AI System | ⏳ Planned | Full provider + routing |
| 5 — Learning Engine | ⏳ Planned | SRS, progress, achievements |
| 6 — Production | ⏳ Planned | Security, perf, deployment |
"# lingoflow" 
