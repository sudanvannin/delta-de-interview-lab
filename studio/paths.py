import os
from pathlib import Path

from sparklab.paths import DATA, ROOT

STUDIO_HOME = Path(__file__).resolve().parent
CONTENT = STUDIO_HOME / "content"
STATIC = STUDIO_HOME / "static"

STUDIO_DATA = DATA / "studio"
DUCKDB_FILE = STUDIO_DATA / "onsite.duckdb"
PARQUET = STUDIO_DATA / "parquet"
WORK = STUDIO_DATA / "work"
LOGS = STUDIO_DATA / "logs"
STORE_DB = Path(os.environ.get("ONSITE_STORE_DB", STUDIO_DATA / "onsite.db"))

__all__ = ["ROOT", "DATA", "STUDIO_HOME", "CONTENT", "STATIC", "STUDIO_DATA", "DUCKDB_FILE", "PARQUET",
           "WORK", "LOGS", "STORE_DB"]
