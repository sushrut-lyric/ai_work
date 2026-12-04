# Every environment variable and every limit of the app, named once.
import os

# Environment: set in .env on a laptop and in the host's settings when deployed.
DATABASE_URL = os.environ.get("DATABASE_URL", "")
APP_PASSPHRASE = os.environ.get("APP_PASSPHRASE", "")
ANTHROPIC_API_KEY = os.environ.get("ANTHROPIC_API_KEY", "")
MODEL = os.environ.get("MODEL", "claude-sonnet-5-5")
# "live", or "replay": tests and CI never call the model.
LLM_MODE = os.environ.get("LLM_MODE", "live")

if LLM_MODE not in ("live", "replay"):
    raise ValueError(f"LLM_MODE must be 'live' or 'replay', not '{LLM_MODE}'")

# Database
RUNNER_ROLE = "sql_runner"
STATEMENT_TIMEOUT_MS = 30_000  # one generated statement may run this long
POOL_MIN_SIZE = 1
POOL_MAX_SIZE = 8
POOL_TIMEOUT_S = 20  # the free database sleeps, so the first connection can be slow

# Passphrase
SESSION_COOKIE = "nct_session"
SESSION_MAX_AGE_S = 60 * 60 * 24 * 30
OPEN_PATHS = ("/api/health", "/api/login")  # everything else under /api needs the passphrase

# Health
LLM_TIMEOUT_S = 30
HEALTH_LLM_MAX_TOKENS = 8
HEALTH_DEEP_CACHE_S = 300  # the role proof and the model call are repeated at most this often

# Tables (FR-101 to FR-105)
MAX_TABLES = 10
MAX_FILE_BYTES = 20 * 1024 * 1024
MAX_ROWS = 200_000
PREVIEW_ROWS = 100
DB_BYTES = 1024**3  # the size of the hosted database
UPLOAD_REFUSE_AT = 0.6  # an upload is refused once the database is this full
COMMON_VALUES = 5  # most common values kept in a column's profile
