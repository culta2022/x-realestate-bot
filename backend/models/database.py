"""SQLite database models and initialization."""
import sqlite3
from pathlib import Path
from datetime import datetime

DB_PATH = Path(__file__).parent.parent.parent / "data" / "app.db"


def get_conn():
    DB_PATH.parent.mkdir(exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """Create all tables if they don't exist."""
    conn = get_conn()
    cur = conn.cursor()

    cur.executescript("""
    CREATE TABLE IF NOT EXISTS research_posts (
        id          INTEGER PRIMARY KEY AUTOINCREMENT,
        post_id     TEXT UNIQUE,
        content     TEXT,
        author      TEXT,
        likes       INTEGER DEFAULT 0,
        reposts     INTEGER DEFAULT 0,
        views       INTEGER DEFAULT 0,
        hashtags    TEXT,
        created_at  TEXT,
        fetched_at  TEXT DEFAULT (datetime('now'))
    );

    CREATE TABLE IF NOT EXISTS generated_posts (
        id              INTEGER PRIMARY KEY AUTOINCREMENT,
        content         TEXT NOT NULL,
        source_ids      TEXT,
        status          TEXT DEFAULT 'pending',
        scheduled_at    TEXT,
        posted_at       TEXT,
        posted_id       TEXT,
        likes           INTEGER DEFAULT 0,
        reposts         INTEGER DEFAULT 0,
        views           INTEGER DEFAULT 0,
        created_at      TEXT DEFAULT (datetime('now'))
    );

    CREATE TABLE IF NOT EXISTS weekly_reviews (
        id              INTEGER PRIMARY KEY AUTOINCREMENT,
        week_start      TEXT,
        week_end        TEXT,
        total_posts     INTEGER DEFAULT 0,
        avg_likes       REAL DEFAULT 0,
        avg_reposts     REAL DEFAULT 0,
        top_post_id     TEXT,
        strategy_notes  TEXT,
        ai_suggestions  TEXT,
        created_at      TEXT DEFAULT (datetime('now'))
    );

    CREATE TABLE IF NOT EXISTS settings (
        key     TEXT PRIMARY KEY,
        value   TEXT,
        updated_at TEXT DEFAULT (datetime('now'))
    );

    INSERT OR IGNORE INTO settings (key, value) VALUES
        ('post_frequency', '3'),
        ('research_keywords', '不動産,マンション,一戸建て,土地,投資,DIY,リノベーション'),
        ('auto_post_enabled', 'false'),
        ('tone', 'professional'),
        ('target_audience', '不動産投資家,マイホーム検討者');
    """)

    conn.commit()
    conn.close()
