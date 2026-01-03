"""Tests for Task 6: Docker Compose, frontend Dockerfile, .env.example, and ADRs."""

import os
import re
import pytest

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))


def _path(*parts: str) -> str:
    return os.path.join(REPO_ROOT, *parts)


def _parse_compose() -> dict:
    """
    Minimal YAML parser for docker-compose.yml using stdlib only.
    Returns a dict with keys matching docker-compose service structure.
    PyYAML (pyyaml) was specified as the preferred parser but is not installed
    in this environment, so we use a lightweight string-based approach.
    """
    try:
        import yaml  # type: ignore[import]
        with open(_path("docker-compose.yml")) as f:
            return yaml.safe_load(f)
    except ImportError:
        pass

    # Fallback: parse the compose file structurally enough for the tests.
    with open(_path("docker-compose.yml")) as f:
        content = f.read()

    # Extract service names from top-level keys under 'services:'
    services: dict = {}
    in_services = False
    current_service: str | None = None
    current_depends: list[str] = []
    current_depends_dict: dict = {}

    for line in content.splitlines():
        stripped = line.rstrip()
        if stripped == "services:":
            in_services = True
            continue
        if in_services:
            # Top-level key other than indented lines signals end of services block
            if stripped and not stripped.startswith(" ") and not stripped.startswith("\t"):
                in_services = False
                continue
            # Service name: 2 spaces + word + colon
            svc_match = re.match(r"^  (\w+):$", stripped)
            if svc_match:
                current_service = svc_match.group(1)
                services[current_service] = {}
                continue
            if current_service and re.match(r"^    depends_on:", stripped):
                services[current_service]["depends_on"] = {}
                continue
            # depends_on list item: "      - backend"
            if current_service and "depends_on" in services.get(current_service, {}):
                list_match = re.match(r"^      - (\w+)$", stripped)
                if list_match:
                    dep = list_match.group(1)
                    if isinstance(services[current_service]["depends_on"], dict):
                        services[current_service]["depends_on"][dep] = {}
                    else:
                        services[current_service]["depends_on"][dep] = {}
                    continue
                # depends_on dict key: "      db:" (6 spaces)
                dep_key = re.match(r"^      (\w+):$", stripped)
                if dep_key:
                    dep = dep_key.group(1)
                    services[current_service]["depends_on"][dep] = {}
                    current_depends_entry = dep
                    continue
                # condition value inside depends_on entry
                cond_match = re.match(r"^        condition:\s*(.+)$", stripped)
                if cond_match:
                    # find the last depends_on key added
                    svc = services[current_service]
                    last_dep = list(svc["depends_on"].keys())[-1]
                    svc["depends_on"][last_dep]["condition"] = cond_match.group(1)
                    continue

    return {"services": services}


def test_docker_compose_file_is_valid_yaml():
    """docker-compose.yml must be parseable and contain db, backend, and frontend services."""
    compose = _parse_compose()
    services = compose.get("services", {})
    assert "db" in services, "Missing 'db' service"
    assert "backend" in services, "Missing 'backend' service"
    assert "frontend" in services, "Missing 'frontend' service"


def test_env_example_contains_required_vars():
    """All three required environment variables must appear in .env.example."""
    with open(_path(".env.example")) as f:
        content = f.read()
    assert "DATABASE_URL" in content, ".env.example missing DATABASE_URL"
    assert "OPENAI_API_KEY" in content, ".env.example missing OPENAI_API_KEY"
    assert "OPENAI_MODEL" in content, ".env.example missing OPENAI_MODEL"


def test_adr_files_exist():
    """All five ADR markdown files must exist and have non-empty content."""
    adrs = [
        "docs/decisions/ADR-001-monolith-over-microservices.md",
        "docs/decisions/ADR-002-vite-react-over-nextjs.md",
        "docs/decisions/ADR-003-rest-over-graphql.md",
        "docs/decisions/ADR-004-compose-over-kubernetes.md",
        "docs/decisions/ADR-005-python-over-golang.md",
    ]
    for adr in adrs:
        full_path = _path(adr)
        assert os.path.isfile(full_path), f"Missing ADR file: {adr}"
        with open(full_path) as f:
            content = f.read().strip()
        assert len(content) > 0, f"ADR file is empty: {adr}"


def test_frontend_dockerfile_has_two_stages():
    """frontend/Dockerfile must have a build stage and an nginx:alpine serve stage."""
    with open(_path("frontend", "Dockerfile")) as f:
        content = f.read()
    assert "AS build" in content, "frontend/Dockerfile missing 'AS build' stage"
    assert "nginx:alpine" in content, "frontend/Dockerfile missing 'nginx:alpine' stage"


def test_backend_depends_on_db_with_health_condition():
    """backend service must depend on db with condition: service_healthy."""
    compose = _parse_compose()
    backend = compose["services"]["backend"]
    depends_on = backend.get("depends_on", {})
    assert "db" in depends_on, "backend.depends_on missing 'db'"
    db_dep = depends_on["db"]
    assert isinstance(db_dep, dict), "backend.depends_on.db must be a mapping"
    assert db_dep.get("condition") == "service_healthy", (
        "backend.depends_on.db.condition must be 'service_healthy'"
    )


def test_frontend_depends_on_backend():
    """frontend service must declare a dependency on backend."""
    compose = _parse_compose()
    frontend = compose["services"]["frontend"]
    depends_on = frontend.get("depends_on", {})
    # depends_on can be a list or a dict
    if isinstance(depends_on, list):
        assert "backend" in depends_on, "frontend.depends_on missing 'backend'"
    else:
        assert "backend" in depends_on, "frontend.depends_on missing 'backend'"
