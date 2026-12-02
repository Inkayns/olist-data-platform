import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
RAW_DATA_DIR = BASE_DIR / "data" / "raw"
SNAPSHOT_PATH = BASE_DIR / "data" / "cloud_snapshot.sqlite"

load_dotenv(BASE_DIR / ".env")


def _read_setting(key: str, default: str = "") -> str:
    val = os.getenv(key)
    if val:
        return val
    try:
        import streamlit as st

        if key in st.secrets:
            return str(st.secrets[key])
    except Exception:
        pass
    return default


def get_pg_config(dbname: str | None = None) -> dict:
    cfg = {
        "host": _read_setting("PG_HOST", "localhost"),
        "port": int(_read_setting("PG_PORT", "5432")),
        "user": _read_setting("PG_USER", "postgres"),
        "password": _read_setting("PG_PASSWORD", ""),
        "dbname": dbname or _read_setting("PG_DATABASE", "olist_dw"),
        "connect_timeout": 3,
    }
    sslmode = _read_setting("PG_SSLMODE", "")
    if sslmode:
        cfg["sslmode"] = sslmode
    return cfg
