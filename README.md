# ClinIQ — Clinical Content Digest Engine

A full-stack application that accelerates medical evidence review by automatically summarizing clinical research articles and making them browsable by specialty and date. Healthcare professionals can quickly surface key findings, confidence scores, and relevant tags from medical literature without reading entire papers.

## Why ClinIQ Matters

Medical professionals face information overload—thousands of articles are published daily in healthcare, yet only a fraction are relevant to a given clinical decision. ClinIQ addresses this by:

- **Automating evidence extraction**: LLM-powered prompt chain reduces a full article to 3-sentence summaries with structured tags
- **Ensuring clinical accuracy**: Pydantic validation guarantees digests conform to the expected schema before storage
- **Deduplicating ingestion**: Content hashing prevents re-processing identical articles, saving API calls and database space
- **Making evidence discoverable**: Specialty and date filtering helps clinicians find relevant summaries at a glance

This is production-ready infrastructure for evidence-based medical workflows—the kind of thing health-tech teams build to power clinical decision support tools.

## Tech Stack

| Layer | Technology | Why This Choice |
|-------|-----------|-----------------|
| **Backend Runtime** | Python 3.12 | Rich LLM ecosystem (OpenAI, LangChain), async-first with FastAPI |
| **Web Framework** | FastAPI | Type-safe, auto-generates OpenAPI docs, async request handling |
| **Data Validation** | Pydantic v2 | Structured LLM output parsing, runtime type safety |
| **Database** | PostgreSQL 16 | ACID guarantees for clinical data, native array types for tags |
| **ORM** | SQLAlchemy 2 (async) | Portable across DBs, async support, strong typing |
| **LLM Integration** | OpenAI SDK | Industry standard, JSON mode for structured output |
| **Frontend** | React 18 + TypeScript | Type-safe UI, React Query for data caching, Vite for fast builds |
| **Data Fetching** | React Query v5 | Automatic caching, background refresh, stale-while-revalidate patterns |
| **Containerization** | Docker + Compose | Reproducible local development, production-ready |
| **Testing** | pytest + httpx | Real database tests via SQLite, async support |
| **Linting & Types** | ruff + mypy | Fast iteration, strict type checking |
| **CI/CD** | GitHub Actions | Free for public repos, runs linting, tests, and image builds on every push |

## Quick Start

### Prerequisites
- Docker & Docker Compose (recommended) OR Python 3.12 + Node.js 20+
- OpenAI API key (get one at [platform.openai.com](https://platform.openai.com))

### Option 1: Docker Compose (Recommended)

```bash
# Clone and enter the repo
git clone https://github.com/yourusername/cliniq
cd cliniq

# Create .env with your OpenAI key
cp .env.example .env
# Edit .env and add OPENAI_API_KEY=sk-...

# Start all services (PostgreSQL, backend API, frontend)
docker compose up --build

# Open your browser
# API docs:  http://localhost:8000/docs
# Frontend:  http://localhost:5173
```

### Option 2: Backend Only (Local Development)

```bash
cd backend

# Create virtual environment
python -m venv venv
source venv/bin/activate  # on Windows: venv\Scripts\activate

# Install dependencies
pip install -e ".[dev]"

# Start PostgreSQL separately (or use Docker)
docker run --rm -p 5432:5432 \
  -e POSTGRES_USER=cliniq \
  -e POSTGRES_PASSWORD=cliniq \
  -e POSTGRES_DB=cliniq \
  postgres:16-alpine

# In another terminal, set environment and start server
export OPENAI_API_KEY=sk-...
export DATABASE_URL=postgresql+asyncpg://cliniq:cliniq@localhost/cliniq
uvicorn app.main:app --reload --port 8000
```

### Option 3: Frontend Only (Against Remote API)

```bash
cd frontend

npm install
export VITE_API_URL=http://localhost:8000
npm run dev
```

## Usage

### Ingest an Article

```bash
curl -X POST http://localhost:8000/articles \
  -H "Content-Type: application/json" \
  -d '{
    "url": "https://example.com/article",
    "title": "Study on Novel COVID-19 Treatment",
    "raw_text": "We conducted a randomized controlled trial..."
  }'
```

**Response (201 Created):**
```json
{
  "id": "550e8400-e29b-41d4-a716-446655440000",
  "article_id": "550e8400-e29b-41d4-a716-446655440001",
  "summary": "Trial showed 85% efficacy. Adverse events were mild. Further study recommended.",
  "confidence": 0.92,
  "tags": ["virology", "vaccines", "clinical-trial"],
  "created_at": "2026-01-04T12:00:00Z",
  "article_url": "https://example.com/article",
  "article_title": "Study on Novel COVID-19 Treatment"
}
```

**Duplicate ingestion (200 OK):**
Same endpoint, same URL → returns existing digest without re-running LLM.

### List Digests with Filters

```bash
# All digests
curl http://localhost:8000/digests

# Filter by specialty tag
curl "http://localhost:8000/digests?tag=cardiology"

# Filter by date range
curl "http://localhost:8000/digests?date_from=2026-01-01&date_to=2026-01-31"

# Combine filters
curl "http://localhost:8000/digests?tag=oncology&date_from=2026-01-01"
```

**Response:**
```json
{
  "items": [
    {
      "id": "550e8400-...",
      "article_id": "...",
      "summary": "...",
      "confidence": 0.92,
      "tags": ["oncology", "breast-cancer"],
      "created_at": "2026-01-04T12:00:00Z",
      "article_url": "https://...",
      "article_title": "..."
    }
  ],
  "total": 1
}
```

### Get Single Digest

```bash
curl http://localhost:8000/digests/550e8400-e29b-41d4-a716-446655440000
```

### Frontend UI

The React app at `http://localhost:5173` provides:
- **Card Grid**: Browse all digests with title, summary preview, tags, and confidence score
- **Filter Bar**: Search by specialty tag and date range
- **Detail Drawer**: Click any card to expand full summary, metadata, and source link

## Project Structure

```
cliniq/
├── backend/
│   ├── app/
│   │   ├── main.py               # FastAPI app, router registration
│   │   ├── routers/
│   │   │   └── articles.py       # POST /articles, GET /digests, GET /digests/{id}
│   │   ├── models.py             # SQLAlchemy ORM: Article, Digest
│   │   ├── schemas.py            # Pydantic: ArticleIn, DigestResult, DigestOut
│   │   ├── database.py           # Async engine, session factory
│   │   └── llm.py                # OpenAI client, prompt chain, result parsing
│   ├── tests/
│   │   └── test_api.py           # 10 integration tests (health, ingest, list, get)
│   ├── Dockerfile                # Multi-stage build, production-ready
│   ├── pyproject.toml            # ruff, mypy, pytest config, dependencies
│   └── mypy.ini                  # Strict mode
│
├── frontend/
│   ├── src/
│   │   ├── main.tsx              # React entry point
│   │   ├── App.tsx               # Root component, QueryClientProvider
│   │   ├── components/
│   │   │   ├── DigestCard.tsx    # Card display with tags
│   │   │   ├── FilterBar.tsx     # Tag + date range controls
│   │   │   └── DetailDrawer.tsx  # Expandable digest detail view
│   │   └── hooks/
│   │       └── useDigests.ts     # React Query hooks for API data
│   ├── vite.config.ts
│   ├── index.html
│   └── package.json
│
├── docker-compose.yml            # PostgreSQL, backend, frontend services
├── .github/
│   └── workflows/
│       └── ci.yml                # GitHub Actions: lint, test, docker build
├── docs/
│   └── decisions/
│       ├── ADR-001-monolith-over-microservices.md
│       ├── ADR-002-vite-react-over-nextjs.md
│       ├── ADR-003-rest-over-graphql.md
│       ├── ADR-004-compose-over-kubernetes.md
│       └── ADR-005-python-over-golang.md
└── README.md
```

## Testing

### Run Backend Tests
```bash
cd backend
pytest tests/ -v
```

All 10 tests pass:
- `test_health` — `/health` endpoint
- `test_ingest_article_returns_201` — New article returns 201
- `test_ingest_duplicate_returns_200` — Duplicate URL returns 200
- `test_ingest_duplicate_calls_llm_only_once` — LLM called once, result cached
- `test_list_digests_empty_returns_empty_list` — Empty DB returns empty list
- `test_list_digests_returns_created_digest` — Created digest appears in list
- `test_list_digests_filter_by_tag_matches` — Tag filter works
- `test_list_digests_filter_by_date_range` — Date range filter works
- `test_get_digest_by_id` — Fetch single digest by ID
- `test_get_digest_not_found` — Non-existent ID returns 404

Tests use an in-memory SQLite database and mock the OpenAI API, so no credentials needed.

### Lint & Type Check
```bash
cd backend
ruff check .     # Fix with: ruff check . --fix
mypy app/
```

## Environment Variables

Create a `.env` file (or `.env.local` in development) with:

```bash
# Required
OPENAI_API_KEY=sk-...

# Optional (defaults shown)
OPENAI_MODEL=gpt-4o-mini
DATABASE_URL=postgresql+asyncpg://cliniq:cliniq@db/cliniq  # Docker Compose default
```

## API Documentation

Once the backend is running, visit `http://localhost:8000/docs` for interactive Swagger UI with:
- All endpoint schemas
- Request/response examples
- Try-it-out feature (if you set `OPENAI_API_KEY`)

## Troubleshooting

### Backend Won't Start: "Cannot Connect to Database"

**Problem:** `psycopg2.OperationalError: could not connect to server: Connection refused`

**Solutions:**
- **Docker Compose**: Did you run `docker compose up`? Check with `docker ps`. If postgres isn't running, ensure your system has enough disk space for the volume.
- **Local PostgreSQL**: Is `postgres` service running?
  - macOS: `brew services start postgresql` or `brew services list` to check status
  - Linux: `sudo systemctl start postgresql`
  - Windows: Start PostgreSQL via Services app or command line
- **Wrong DATABASE_URL**: Verify format is `postgresql+asyncpg://USER:PASS@HOST:PORT/DB`
  - Docker Compose default: `postgresql+asyncpg://cliniq:cliniq@db/cliniq`
  - Local: `postgresql+asyncpg://postgres:password@localhost:5432/cliniq` (adjust user/pass/port)
- **Port already in use**: Postgres defaults to 5432. Change with `docker run -p 5433:5432 postgres:16` and update `DATABASE_URL`

### "ModuleNotFoundError: No module named 'app'"

**Problem:** Backend tests or uvicorn can't import app

**Solutions:**
- **Not in backend directory**: Ensure you're in the `backend/` folder before running pytest/uvicorn
- **Virtual environment not activated**: `source venv/bin/activate` (or `venv\Scripts\activate` on Windows)
- **Dependencies not installed**: `pip install -e ".[dev]"`
- **Python path issue**: From the backend root, try `export PYTHONPATH=. && pytest tests/`

### "Unexpected EOF while parsing" in Frontend

**Problem:** `SyntaxError: Unexpected EOF while parsing` when running tests

**Solutions:**
- This usually indicates a corrupted `.pyc` cache file
- Clean: `find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null`
- Or in backend: `rm -rf app/__pycache__ tests/__pycache__`

### OpenAI API Errors: 401, 429, Rate Limiting

**Problem:** `AuthenticationError: Error code: 401` or `RateLimitError`

**Solutions:**
- **Invalid key**: Check `OPENAI_API_KEY` is correct; copy fresh from [platform.openai.com/api-keys](https://platform.openai.com/api-keys)
- **Expired key**: Keys can expire or be revoked; regenerate a new one in the dashboard
- **Rate limit (429)**: OpenAI has usage limits on free accounts. Wait a minute or upgrade to a paid account at [openai.com/account/billing](https://openai.com/account/billing)
- **No credits**: Free trial credits expire after 3 months; add a payment method to continue
- **Using wrong model**: `OPENAI_MODEL` must be available in your account (e.g., `gpt-4o-mini`, `gpt-4o`)

### "CORS Error" in Browser Console

**Problem:** Frontend can't reach backend: `Access to XMLHttpRequest at 'http://localhost:8000/digests' from origin 'http://localhost:5173' has been blocked by CORS policy`

**Solutions:**
- **Docker Compose**: Backend should auto-trust localhost:5173. Restart with `docker compose down && docker compose up --build`
- **Manual setup**: Backend doesn't currently enable CORS. To test locally:
  - Use browser DevTools → Network tab to verify request goes to correct URL
  - Ensure frontend `VITE_API_URL` matches backend port (default 8000)
  - Frontend proxy config (not included): Some teams add a proxy in `vite.config.ts` to rewrite API requests
- **Wrong URL**: Check `VITE_API_URL` environment variable; default is `http://localhost:8000`

### Vite Build Error: "Cannot find module '@vitejs/plugin-react'"

**Problem:** `Error: Cannot find module '@vitejs/plugin-react'`

**Solutions:**
- **Dependencies not installed**: `cd frontend && npm install`
- **node_modules corrupted**: 
  - Delete: `rm -rf node_modules package-lock.json`
  - Reinstall: `npm install`
  - On Windows, if deletion fails due to path length: `npm install --legacy-peer-deps`
- **Node version mismatch**: Ensure Node.js 18+ (`node --version`). If too old:
  - macOS: `brew upgrade node`
  - Linux: `nvm install node` (if using nvm)
  - Windows: Download from [nodejs.org](https://nodejs.org)

### Port 5173 or 8000 Already in Use

**Problem:** `error listen EADDRINUSE: address already in use :::8000`

**Solutions:**
- **Find process using port**:
  - Linux/macOS: `lsof -i :8000` or `lsof -i :5173`
  - Windows: `netstat -ano | findstr :8000` then `taskkill /PID <PID> /F`
- **Use different port**:
  - Backend: `uvicorn app.main:app --port 8001`
  - Frontend: `npm run dev -- --port 5174`
- **Docker Compose**: Change ports in `docker-compose.yml`:
  ```yaml
  backend:
    ports:
      - "8001:8000"  # map 8001 on host → 8000 in container
  frontend:
    ports:
      - "5174:80"
  ```

### "Digest not found" on Frontend (404)

**Problem:** Frontend loads but showing "Error: 404 Digest not found" or empty grid

**Solutions:**
- **No digests ingested**: The DB starts empty. Ingest an article first via API or add test data
- **API not returning data**: Check browser DevTools Network tab; does `/digests` request succeed?
  - If 500 error: Check backend logs with `docker compose logs backend`
  - If 404: Ensure you're calling `GET /digests`, not a typo
- **API URL mismatch**: Frontend talks to `VITE_API_URL`; ensure it matches where backend runs
  - Docker Compose: `http://localhost:8000`
  - Local dev: `http://127.0.0.1:8000`

### Tests Fail: "UNIQUE constraint failed: articles.url_hash"

**Problem:** `IntegrityError: (sqlite3.IntegrityError) UNIQUE constraint failed: articles.url_hash`

**Solutions:**
- **Test data collision**: Tests are using mock data that collides. This is a test setup issue.
- **Fix**: Clear SQLite DB between test runs. Backend already does this via `async_sessionmaker`, but if using persistent DB:
  - Delete DB file: `rm cliniq.db`
  - Reset Docker volume: `docker compose down -v && docker compose up --build`

### "JSON object as result of an expression" Error (SQLite)

**Problem:** `Syntax error in JSON function: invalid JSON, near "'tag1'" at line 1`

**Solutions:**
- **Using SQLite instead of PostgreSQL**: Tests do this intentionally with JSON fallback, but production should use PostgreSQL
- **If needed, use PostgreSQL locally**:
  - Docker: `docker run -p 5432:5432 -e POSTGRES_PASSWORD=cliniq postgres:16`
  - Set `DATABASE_URL=postgresql+asyncpg://postgres:cliniq@localhost:5432/postgres`

### Docker Build Fails: "No space left on device"

**Problem:** `no space left on device` during `docker compose up --build`

**Solutions:**
- **Clean up Docker**: 
  ```bash
  docker system prune -a
  docker volume prune
  ```
- **Check disk space**: `df -h`
- **Remove unused images**: `docker images | grep none | awk '{print $3}' | xargs docker rmi`

### macOS: "Docker daemon is not running"

**Problem:** `Cannot connect to the Docker daemon at unix:///var/run/docker.sock`

**Solutions:**
- **Start Docker Desktop**: Open Applications → Docker
- **Via CLI**: `open /Applications/Docker.app`
- **Check status**: `docker --version` should succeed after Docker starts

### Windows: WSL or Git Bash Issues

**Problem:** Scripts fail, line ending errors, or path issues

**Solutions:**
- **Use WSL 2 backend**: Docker Desktop settings → Resources → WSL 2 engine
- **Line endings**: Git might convert `\n` to `\r\n`
  - `git config core.autocrlf false`
  - Re-clone if needed
- **Paths**: Use forward slashes in commands: `./backend` not `.\backend`
- **Python not found**: Ensure Python is in PATH; test with `python --version`

## Contributing

1. Create a feature branch: `git checkout -b feature/your-feature`
2. Make changes and test: `cd backend && pytest tests/ && ruff check . && mypy app/`
3. Push and open a Pull Request

The CI pipeline (GitHub Actions) will automatically lint, type-check, test, and build the Docker image. All checks must pass before merge.

## License

MIT (see LICENSE file if included)

## Questions?

- Check [API docs](http://localhost:8000/docs) for endpoint details
- Review [architecture decisions](docs/decisions/) for design rationale
- File an issue on GitHub with error logs and environment details
