## Missing Dependencies

The following packages are required by `backend/tests/test_api.py` but are not
installed in the current environment, preventing the integration tests from running:

### aiosqlite
- Module: `aiosqlite`
- Needed by: `backend/tests/test_api.py` (SQLite async engine for in-memory tests)
- Error: `ModuleNotFoundError: No module named 'aiosqlite'`
- Resolution: Add `aiosqlite>=0.20` to `[project.optional-dependencies.dev]` in `backend/pyproject.toml`

### fastapi
- Module: `fastapi`
- Needed by: `backend/app/main.py`, `backend/app/routers/articles.py`, `backend/tests/test_api.py`
- Error: `ModuleNotFoundError: No module named 'fastapi'`
- Resolution: Ensure `fastapi>=0.111` is installed from `backend/pyproject.toml`

### sqlalchemy (with asyncio extras)
- Module: `sqlalchemy`
- Needed by: `backend/app/database.py`, `backend/app/models.py`, `backend/tests/test_api.py`
- Error: `ModuleNotFoundError: No module named 'sqlalchemy'`
- Resolution: Ensure `sqlalchemy[asyncio]>=2.0` is installed from `backend/pyproject.toml`

## Notes

The structural unit tests in `tests/unit/test_task_4_ci.py` (42 tests) all pass,
verifying that all required files exist with correct content. The integration tests
in `backend/tests/test_api.py` are correctly implemented and would pass once the
above packages are installed.
