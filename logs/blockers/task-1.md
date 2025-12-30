## Missing Dependency

- Module: `sqlalchemy` (and `asyncpg`)
- Needed by: `backend/app/models.py`, `backend/app/database.py`, `tests/unit/test_task_1_setup.py`
- Error: `ModuleNotFoundError: No module named 'sqlalchemy'`

### Context

The `pre_install` stage failed to install the backend package (see `logs/pre_install_errors.log`).
The `pip install -e .` command in `/app/projects/project-98675e6e/backend` exited with code 2,
meaning SQLAlchemy and asyncpg were never installed into the Python environment.

### Impact

All six unit tests in `tests/unit/test_task_1_setup.py` fail at collection time with an
`ImportError` because the test module imports `sqlalchemy.ext.asyncio.AsyncSession` at the
top level.

### Implementation Status

The implementation files are correct and complete:
- `backend/app/models.py` — Article and Digest ORM models with all required columns
- `backend/app/database.py` — async engine, session factory, `get_db()`, `create_tables()`
- `backend/mypy.ini` — mypy strict config
- `docker-compose.yml` — PostgreSQL 16 service with health check

Tests will pass once `sqlalchemy[asyncio]>=2.0` and `asyncpg>=0.29` are installed.
