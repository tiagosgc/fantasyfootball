"""Configuration from environment with defaults."""

import os
from pathlib import Path

# FPL API
FPL_BASE_URL = os.environ.get("FPL_BASE_URL", "https://fantasy.premierleague.com/api")

# Database
def _default_db_path() -> Path:
    try:
        return Path(__file__).resolve().parent.parent / "fantasy.duckdb"
    except NameError:
        return Path("fantasy.duckdb")


DB_PATH = Path(os.environ.get("FANTASY_DB_PATH", os.environ.get("DB_PATH", str(_default_db_path()))))

# League (for sync and context)
LEAGUE_ID = os.environ.get("FPL_LEAGUE_ID", "")
INITIAL_BALANCE = float(os.environ.get("FANTASY_INITIAL_BALANCE", "0"))
