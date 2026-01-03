# ADR-004: Docker Compose over Kubernetes

## Status

Accepted

## Context

ClinIQ consists of three containerized services: a PostgreSQL database, a FastAPI backend, and a React frontend served via nginx. These services need to be orchestrated so that they start in the correct order, share a network, and are easy to run both locally and in CI.

Two orchestration options were considered:

1. **Docker Compose** — a single `docker-compose.yml` file that defines all services, networks, and volumes and starts them with `docker compose up --build`.
2. **Kubernetes (K8s)** — a production-grade container orchestration platform requiring Deployments, Services, ConfigMaps, Secrets, PersistentVolumeClaims, and optionally Helm charts.

## Decision

We will use **Docker Compose** rather than Kubernetes.

## Rationale

- **Two application containers.** With only a backend and a frontend (plus a database), the overhead of Kubernetes manifests — Deployments, Services, Ingress controllers, PVCs — is entirely disproportionate to the complexity being managed.
- **Local development simplicity.** `docker compose up --build` is a single command that any developer can run without installing `kubectl`, `minikube`, `kind`, or a cloud provider CLI. Kubernetes local setups (Docker Desktop K8s, minikube, k3d) add friction and resource consumption.
- **CI compatibility.** GitHub Actions runners support Docker and Docker Compose natively. Running `docker compose up -d` in CI is trivial; setting up a full K8s cluster in CI requires additional infrastructure.
- **Operational overhead.** Kubernetes requires managing control plane components, etcd, admission controllers, and RBAC policies. For a two-container application, this overhead provides no benefit.
- **Health checks and ordering.** Docker Compose supports `depends_on` with `condition: service_healthy`, which is sufficient to enforce startup ordering (backend waits for DB health check; frontend waits for backend).

## Consequences

**Positive:**
- Entire stack starts with one command: `docker compose up --build`.
- Easy to share with new developers; no K8s knowledge required.
- Works on Linux, macOS, and Windows with Docker Desktop.
- `pgdata` named volume provides persistent storage without PVC configuration.

**Negative:**
- Docker Compose is not suitable for production deployments requiring horizontal scaling, rolling updates, or automatic failover across nodes.
- If ClinIQ is deployed to a cloud provider in production, a migration to Kubernetes or a managed container service (ECS, Cloud Run) would be required.
- No built-in secrets management; `.env` files are used for local development.
