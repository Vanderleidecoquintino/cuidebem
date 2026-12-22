import hashlib
import os
import random
import sqlite3
from datetime import datetime

try:
    import streamlit as st
    _DATABASE_URL = st.secrets.get("DATABASE_URL", "") or os.environ.get("DATABASE_URL", "")
except Exception:
    _DATABASE_URL = os.environ.get("DATABASE_URL", "")

USE_PG = bool(_DATABASE_URL and _DATABASE_URL.startswith(("postgres://", "postgresql://")))
DB_PATH = "cuidabem.db"

if USE_PG:
    import psycopg2
    import psycopg2.extras


def _get_conn():
    if USE_PG:
        url = _DATABASE_URL.replace("postgres://", "postgresql://", 1)
        return psycopg2.connect(url)
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn
