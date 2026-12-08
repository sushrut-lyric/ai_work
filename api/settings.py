# Every environment variable and every limit of the app, named once.
import os
from pathlib import Path

# Environment: set in .env on a laptop and in the host's settings when deployed.
DATABASE_URL = os.environ.get("DATABASE_URL", "")
APP_PASSPHRASE = os.environ.get("APP_PASSPHRASE", "")
ANTHROPIC_API_KEY = os.environ.get("ANTHROPIC_API_KEY", "")
MODEL = os.environ.get("MODEL", "claude-sonnet-5-5")
# "live", or "replay": tests and CI never call the model.
LLM_MODE = os.environ.get("LLM_MODE", "live")

if LLM_MODE not in ("live", "replay"):
    raise ValueError(f"LLM_MODE must be 'live' or 'replay', not '{LLM_MODE}'")

# What the agent is told: Markdown files, outside the Python
SKILL_DIR = Path(__file__).resolve().parent.parent / "skill"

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

# One workspace, one note (FR-126). The page and the API both name it by this id.
NOTE_ID = "n1"

# A note
MAX_STEPS = 40  # 6 Dec 2026: a pasted query and the large-note gate (F17) need more than 12
MAX_CHECKS = 6
MAX_STEP_ROWS = 5_000_000  # a step that makes more rows than this is stopped
HASH_CHARS = 12
KEPT_RUNS = 2  # the run of the current version and the one before it

# An ask (FR-107, 5.7 and 5.11)
ASK_SECONDS = 120
TOOL_ROUNDS = 8  # rounds that did something. Rounds that only opened skill files are not counted
SKILL_READS = 6  # rounds that only opened skill files, at most, in one ask
REPAIRS = 3
ASK_TOKEN_CEILING = 150_000  # input and output tokens added over all rounds of one ask
ASK_MAX_TOKENS = 8_000  # one reply of the model
ASK_CALL_TIMEOUT_S = 100  # a note is thousands of output tokens, so longer than a health check
QUERY_ROWS = 50  # rows of a query that go to the model
PROFILE_COLUMNS = 40  # columns of a table that are profiled for the model
SAMPLE_ROWS = 5  # sample rows of a table that go to the model. 0 sends none
HISTORY_ASKS = 6  # earlier asks the model is reminded of

# Explore (phase 3)
MAX_VISUALS = 12  # visuals a note keeps

# Find out why (phase 4)
FOLLOW_ROWS = 100  # follow and Left out send the count and this many rows per table
LENS_SORTS = 3  # a table under the page sorts on at most this many columns
LENS_RULES = 10  # and filters with at most this many rules
DOWNLOAD_MAX = 200_000  # rows in one CSV: as many as an upload may hold

# A check from Explore (M18, G12)
ONE_OF_MOST = 8  # "one of its values" is offered for a column with at most this many
