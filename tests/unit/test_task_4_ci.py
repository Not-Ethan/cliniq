"""Structural tests for Task 4: integration tests, Dockerfile, and CI pipeline.

These tests verify that the required files exist and contain the expected
structure, without needing to import fastapi or sqlalchemy.
"""
from __future__ import annotations

import os
import re

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))


def _path(*parts: str) -> str:
    return os.path.join(REPO_ROOT, *parts)


def _read(path: str) -> str:
    with open(path) as f:
        return f.read()


# ---------------------------------------------------------------------------
# backend/tests/test_api.py
# ---------------------------------------------------------------------------


class TestTestApiFile:
    def test_test_api_file_exists(self) -> None:
        assert os.path.isfile(
            _path("backend", "tests", "test_api.py")
        ), "backend/tests/test_api.py must exist"

    def test_test_api_imports_app(self) -> None:
        content = _read(_path("backend", "tests", "test_api.py"))
        assert "from app.main import app" in content, (
            "test_api.py must import app from app.main"
        )

    def test_test_api_imports_get_db(self) -> None:
        content = _read(_path("backend", "tests", "test_api.py"))
        assert "get_db" in content, "test_api.py must reference get_db"

    def test_test_api_has_async_client_fixture(self) -> None:
        content = _read(_path("backend", "tests", "test_api.py"))
        assert "AsyncClient" in content, (
            "test_api.py must use httpx.AsyncClient"
        )
        assert "ASGITransport" in content, (
            "test_api.py must use ASGITransport"
        )

    def test_test_api_has_sqlite_engine(self) -> None:
        content = _read(_path("backend", "tests", "test_api.py"))
        assert "sqlite+aiosqlite" in content, (
            "test_api.py must use sqlite+aiosqlite in-memory engine"
        )

    def test_test_api_patches_run_digest(self) -> None:
        content = _read(_path("backend", "tests", "test_api.py"))
        assert "app.routers.articles.run_digest" in content, (
            "test_api.py must patch app.routers.articles.run_digest"
        )

    def test_test_api_has_health_test(self) -> None:
        content = _read(_path("backend", "tests", "test_api.py"))
        assert "test_health" in content, "test_api.py must have test_health function"

    def test_test_api_has_ingest_201_test(self) -> None:
        content = _read(_path("backend", "tests", "test_api.py"))
        assert "test_ingest_article_returns_201" in content or (
            "201" in content and "ingest" in content.lower()
        ), "test_api.py must test POST /articles returns 201"

    def test_test_api_has_duplicate_200_test(self) -> None:
        content = _read(_path("backend", "tests", "test_api.py"))
        assert "duplicate" in content.lower() and "200" in content, (
            "test_api.py must test duplicate URL returns 200"
        )

    def test_test_api_has_llm_call_count_test(self) -> None:
        content = _read(_path("backend", "tests", "test_api.py"))
        assert "call_count" in content, (
            "test_api.py must assert LLM call count for idempotency"
        )

    def test_test_api_has_empty_list_test(self) -> None:
        content = _read(_path("backend", "tests", "test_api.py"))
        assert '{"items": [], "total": 0}' in content or (
            "items" in content and "total" in content and "0" in content
        ), "test_api.py must test empty digest list"

    def test_test_api_has_tag_filter_test(self) -> None:
        content = _read(_path("backend", "tests", "test_api.py"))
        assert "tag" in content and "filter" in content.lower(), (
            "test_api.py must test tag filtering"
        )

    def test_test_api_has_date_range_filter_test(self) -> None:
        content = _read(_path("backend", "tests", "test_api.py"))
        assert "date_from" in content or "date_range" in content, (
            "test_api.py must test date range filtering"
        )

    def test_test_api_has_404_test(self) -> None:
        content = _read(_path("backend", "tests", "test_api.py"))
        assert "404" in content, "test_api.py must test 404 response for unknown digest"

    def test_test_api_has_valid_article_payload(self) -> None:
        content = _read(_path("backend", "tests", "test_api.py"))
        assert "pubmed" in content, (
            "test_api.py must use a pubmed URL in the test payload"
        )

    def test_test_api_has_dependency_override(self) -> None:
        content = _read(_path("backend", "tests", "test_api.py"))
        assert "dependency_overrides" in content, (
            "test_api.py must override app.dependency_overrides[get_db]"
        )

    def test_test_api_uses_asyncmock_for_llm(self) -> None:
        content = _read(_path("backend", "tests", "test_api.py"))
        assert "AsyncMock" in content, (
            "test_api.py must use AsyncMock to patch run_digest"
        )


# ---------------------------------------------------------------------------
# backend/Dockerfile
# ---------------------------------------------------------------------------


class TestDockerfile:
    def test_dockerfile_exists(self) -> None:
        assert os.path.isfile(_path("backend", "Dockerfile")), (
            "backend/Dockerfile must exist"
        )

    def test_dockerfile_uses_python_312_slim(self) -> None:
        content = _read(_path("backend", "Dockerfile"))
        assert "python:3.12-slim" in content, (
            "Dockerfile must use python:3.12-slim base image"
        )

    def test_dockerfile_sets_workdir(self) -> None:
        content = _read(_path("backend", "Dockerfile"))
        assert "WORKDIR /app/backend" in content, (
            "Dockerfile must set WORKDIR to /app/backend"
        )

    def test_dockerfile_copies_pyproject_toml(self) -> None:
        content = _read(_path("backend", "Dockerfile"))
        assert "COPY pyproject.toml" in content, (
            "Dockerfile must COPY pyproject.toml"
        )

    def test_dockerfile_installs_dev_deps(self) -> None:
        content = _read(_path("backend", "Dockerfile"))
        assert 'pip install' in content and '".[dev]"' in content, (
            "Dockerfile must install .[dev] dependencies"
        )

    def test_dockerfile_copies_app(self) -> None:
        content = _read(_path("backend", "Dockerfile"))
        assert "COPY app/" in content, "Dockerfile must COPY app/ directory"

    def test_dockerfile_exposes_8000(self) -> None:
        content = _read(_path("backend", "Dockerfile"))
        assert "EXPOSE 8000" in content, "Dockerfile must EXPOSE 8000"

    def test_dockerfile_has_uvicorn_cmd(self) -> None:
        content = _read(_path("backend", "Dockerfile"))
        assert "uvicorn" in content and "app.main:app" in content, (
            "Dockerfile CMD must start uvicorn with app.main:app"
        )

    def test_dockerfile_cmd_binds_all_interfaces(self) -> None:
        content = _read(_path("backend", "Dockerfile"))
        assert "0.0.0.0" in content, (
            "Dockerfile CMD must bind to 0.0.0.0 for container networking"
        )


# ---------------------------------------------------------------------------
# .github/workflows/ci.yml
# ---------------------------------------------------------------------------


class TestCiYml:
    def test_ci_yml_exists(self) -> None:
        assert os.path.isfile(_path(".github", "workflows", "ci.yml")), (
            ".github/workflows/ci.yml must exist"
        )

    def test_ci_yml_has_push_trigger(self) -> None:
        content = _read(_path(".github", "workflows", "ci.yml"))
        assert "push:" in content or "push" in content, (
            "ci.yml must trigger on push"
        )

    def test_ci_yml_has_pull_request_trigger(self) -> None:
        content = _read(_path(".github", "workflows", "ci.yml"))
        assert "pull_request" in content, "ci.yml must trigger on pull_request"

    def test_ci_yml_has_test_job(self) -> None:
        content = _read(_path(".github", "workflows", "ci.yml"))
        assert "test:" in content, "ci.yml must have a 'test' job"

    def test_ci_yml_has_docker_job(self) -> None:
        content = _read(_path(".github", "workflows", "ci.yml"))
        assert "docker:" in content, "ci.yml must have a 'docker' job"

    def test_ci_yml_docker_needs_test(self) -> None:
        content = _read(_path(".github", "workflows", "ci.yml"))
        assert "needs: test" in content, (
            "ci.yml docker job must declare 'needs: test'"
        )

    def test_ci_yml_uses_ubuntu_latest(self) -> None:
        content = _read(_path(".github", "workflows", "ci.yml"))
        assert "ubuntu-latest" in content, (
            "ci.yml must use ubuntu-latest runner"
        )

    def test_ci_yml_uses_python_312(self) -> None:
        content = _read(_path(".github", "workflows", "ci.yml"))
        assert '"3.12"' in content or "'3.12'" in content or "3.12" in content, (
            "ci.yml must set up Python 3.12"
        )

    def test_ci_yml_runs_ruff(self) -> None:
        content = _read(_path(".github", "workflows", "ci.yml"))
        assert "ruff check" in content, "ci.yml must run ruff check"

    def test_ci_yml_runs_mypy(self) -> None:
        content = _read(_path(".github", "workflows", "ci.yml"))
        assert "mypy" in content, "ci.yml must run mypy"

    def test_ci_yml_runs_pytest(self) -> None:
        content = _read(_path(".github", "workflows", "ci.yml"))
        assert "pytest" in content, "ci.yml must run pytest"

    def test_ci_yml_builds_docker_image(self) -> None:
        content = _read(_path(".github", "workflows", "ci.yml"))
        assert "docker build" in content and "cliniq-backend" in content, (
            "ci.yml must build the cliniq-backend Docker image"
        )

    def test_ci_yml_smoke_tests_docker_image(self) -> None:
        content = _read(_path(".github", "workflows", "ci.yml"))
        assert "docker run" in content and "app.main" in content, (
            "ci.yml must smoke-test the Docker image by importing app.main"
        )

    def test_ci_yml_uses_actions_checkout(self) -> None:
        content = _read(_path(".github", "workflows", "ci.yml"))
        assert "actions/checkout@v4" in content, (
            "ci.yml must use actions/checkout@v4"
        )

    def test_ci_yml_uses_setup_python(self) -> None:
        content = _read(_path(".github", "workflows", "ci.yml"))
        assert "actions/setup-python@v5" in content, (
            "ci.yml must use actions/setup-python@v5"
        )

    def test_ci_yml_backend_working_directory(self) -> None:
        content = _read(_path(".github", "workflows", "ci.yml"))
        assert "working-directory: backend" in content, (
            "ci.yml test job must set working-directory to backend"
        )
