# Task 6: Docker Integration + ADRs

## System Overview

This task completes the full-stack Docker Compose setup so that `docker compose up --build` starts the PostgreSQL database, the FastAPI backend, and the React frontend in a single command. The frontend is built inside a Node container and served via a lightweight nginx image. An `.env.example` file documents all required environment variables. Five Architecture Decision Records (ADRs) are added under `docs/decisions/` explaining the key technology choices made throughout the project.

## Files to Implement

### docker-compose.yml (final version)

**Responsibilities:**
- Retain the `db` service (from task-1) and `backend` service (from task-4) unchanged
- Add a `frontend` service that builds from `./frontend` and serves the Vite production build via nginx on port 5173
- Wire `VITE_API_URL` build arg to point the frontend at the backend service
- Frontend `depends_on: backend`

**Public Interface:**
```yaml
services:
  db:
    image: postgres:16-alpine
    environment:
      POSTGRES_USER: cliniq
      POSTGRES_PASSWORD: cliniq
      POSTGRES_DB: cliniq
    ports:
      - "5432:5432"
    volumes:
      - pgdata:/var/lib/postgresql/data
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U cliniq"]
      interval: 5s
      timeout: 5s
      retries: 5

  backend:
    build: ./backend
    ports:
      - "8000:8000"
    environment:
      DATABASE_URL: postgresql+asyncpg://cliniq:cliniq@db/cliniq
      OPENAI_API_KEY: ${OPENAI_API_KEY}
      OPENAI_MODEL: ${OPENAI_MODEL:-gpt-4o-mini}
    depends_on:
      db:
        condition: service_healthy
    env_file:
      - .env

  frontend:
    build:
      context: ./frontend
      args:
        VITE_API_URL: http://localhost:8000
    ports:
      - "5173:80"
    depends_on:
      - backend

volumes:
  pgdata:
```

---

### frontend/Dockerfile

**Responsibilities:**
- Stage 1 `build`: use `node:20-alpine`, copy `package.json`, run `npm ci`, copy src, run `npm run build`
- Stage 2 `serve`: use `nginx:alpine`, copy `/app/dist` from build stage into `/usr/share/nginx/html`
- Expose port 80
- Cross-platform: uses `linux/amd64`-compatible base images that also work on ARM64

**Public Interface:**
```dockerfile
# Stage 1: build
FROM node:20-alpine AS build
WORKDIR /app
COPY package*.json ./
RUN npm ci
COPY . .
RUN npm run build

# Stage 2: serve
FROM nginx:alpine
COPY --from=build /app/dist /usr/share/nginx/html
EXPOSE 80
CMD ["nginx", "-g", "daemon off;"]
```

---

### .env.example

**Responsibilities:**
- Document all required environment variables with placeholder values
- Include `DATABASE_URL`, `OPENAI_API_KEY`, `OPENAI_MODEL`

**Public Interface:**
```env
# PostgreSQL connection (used by the backend service)
DATABASE_URL=postgresql+asyncpg://cliniq:cliniq@db/cliniq

# OpenAI API key — required for the LLM digest pipeline
OPENAI_API_KEY=sk-your-key-here

# OpenAI model (optional, defaults to gpt-4o-mini)
OPENAI_MODEL=gpt-4o-mini
```

---

### docs/decisions/ADR-001-monolith-over-microservices.md

**Responsibilities:**
- Record the decision to use a single FastAPI service rather than splitting ingest and query into separate microservices
- State context (project scope, team size), decision, and consequences

---

### docs/decisions/ADR-002-vite-react-over-nextjs.md

**Responsibilities:**
- Record the decision to use React + Vite (SPA) rather than Next.js
- Justify: SSR adds unnecessary complexity for an internal HCP tool; Vite is simpler and faster to develop

---

### docs/decisions/ADR-003-rest-over-graphql.md

**Responsibilities:**
- Record the decision to use REST instead of GraphQL
- Justify: query needs are fixed and simple; REST is lower complexity and better understood by the target audience

---

### docs/decisions/ADR-004-compose-over-kubernetes.md

**Responsibilities:**
- Record the decision to use Docker Compose instead of Kubernetes
- Justify: two-container setup; K8s overhead is not justified; Compose is cross-platform and easy to run locally

---

### docs/decisions/ADR-005-python-over-golang.md

**Responsibilities:**
- Record the decision to use Python instead of Go for the backend
- Justify: LLM ecosystem maturity (OpenAI Python SDK, LangChain); faster iteration; Pydantic for validation

## Dependency Contracts (Read-Only)

### From task-3: backend/app/main.py

```python
app: FastAPI  # FastAPI application; container must start uvicorn on 0.0.0.0:8000
```

### From task-4: backend/Dockerfile

```dockerfile
# Backend Dockerfile already created in task-4; docker-compose references ./backend
```

### From task-5: frontend/

```
frontend/package.json       # must have "build" script producing dist/
frontend/vite.config.ts     # must work in production build mode
frontend/src/               # all component source files
```

## Test Expectations

### Integration / Smoke Tests

This task primarily produces infrastructure and documentation files. Tests verify Docker build and compose correctness rather than unit logic.

- [ ] `test_docker_compose_file_is_valid_yaml`: Parse `docker-compose.yml` with PyYAML; assert no exceptions; assert keys `services.db`, `services.backend`, `services.frontend` all present
- [ ] `test_env_example_contains_required_vars`: Read `.env.example`; assert it contains `DATABASE_URL`, `OPENAI_API_KEY`, `OPENAI_MODEL`
- [ ] `test_adr_files_exist`: Assert all five `docs/decisions/ADR-00*.md` files exist and have non-empty content
- [ ] `test_frontend_dockerfile_has_two_stages`: Read `frontend/Dockerfile`; assert it contains both `AS build` and `nginx:alpine`
- [ ] `test_backend_depends_on_db_with_health_condition`: Parse compose YAML; assert `services.backend.depends_on.db.condition == "service_healthy"`
- [ ] `test_frontend_depends_on_backend`: Parse compose YAML; assert `services.frontend.depends_on` includes `backend`

### Test Data Requirements

- All tests read actual files from the repository — no external fixtures needed
- PyYAML (`pyyaml`) must be available in the test environment

### Mocking Requirements

- No mocking required; tests verify file contents and YAML structure only
- Do NOT attempt to run `docker compose up` in automated tests
