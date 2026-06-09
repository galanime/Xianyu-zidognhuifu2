from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from datetime import date
from pathlib import Path
from urllib.parse import urlparse

from app.core.settings import DATA_DIR, settings


PRODUCT_QUOTA_KEY = "product_quota_used"
PRODUCT_QUOTA_DATE_KEY = "product_quota_date"
COPY_QUOTA_KEY = "copy_quota_used"
COPY_QUOTA_DATE_KEY = "copy_quota_date"
CHAT_HOURS_KEY = "chat_hours_used"
CHAT_HOURS_DATE_KEY = "chat_hours_date"


QUOTA_STATE_GROUPS = [
    (PRODUCT_QUOTA_KEY, PRODUCT_QUOTA_DATE_KEY),
    (COPY_QUOTA_KEY, COPY_QUOTA_DATE_KEY),
    (CHAT_HOURS_KEY, CHAT_HOURS_DATE_KEY),
]


def _resolve_sqlite_path(database_url: str) -> Path:
    if database_url.startswith("sqlite:///"):
        return Path(database_url.replace("sqlite:///", "", 1))
    parsed = urlparse(database_url)
    return Path(parsed.path)


DB_PATH = _resolve_sqlite_path(settings.database_url)
DB_PATH.parent.mkdir(parents=True, exist_ok=True)

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS user (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    phone VARCHAR(20) UNIQUE NOT NULL,
    vip_type TINYINT DEFAULT 0,
    vip_expire_time DATETIME NULL,
    create_time DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS product_data (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    category VARCHAR(50),
    title TEXT,
    price FLOAT,
    sell_count INTEGER,
    compete_level VARCHAR(20),
    score_label VARCHAR(20) DEFAULT '观望',
    ai_suggest TEXT,
    update_time DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS copy_record (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    keyword TEXT,
    style VARCHAR(20),
    title_content TEXT,
    detail_content TEXT,
    create_time DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS chat_record (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    buyer_id VARCHAR(50),
    question TEXT,
    reply TEXT,
    is_auto TINYINT,
    intent VARCHAR(30) DEFAULT 'general',
    reason TEXT DEFAULT '',
    create_time DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS app_state (
    state_key TEXT PRIMARY KEY,
    state_value TEXT NOT NULL,
    update_time DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS reply_rule (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    intent VARCHAR(30) DEFAULT 'general',
    trigger_keyword TEXT NOT NULL,
    reply_template TEXT NOT NULL,
    enabled TINYINT DEFAULT 1,
    create_time DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_product_category_update_time
ON product_data(category, update_time DESC);

CREATE INDEX IF NOT EXISTS idx_copy_create_time
ON copy_record(create_time DESC);

CREATE INDEX IF NOT EXISTS idx_chat_buyer_create_time
ON chat_record(buyer_id, create_time DESC);
"""


DEFAULT_APP_STATE = {
    "chat_enabled": "off",
    "chat_time_range": "09:00-17:00",
    "current_account": settings.default_account,
    PRODUCT_QUOTA_KEY: "0",
    PRODUCT_QUOTA_DATE_KEY: "",
    COPY_QUOTA_KEY: "0",
    COPY_QUOTA_DATE_KEY: "",
    CHAT_HOURS_KEY: "0",
    CHAT_HOURS_DATE_KEY: "",
    "chat_last_reply_at": "",
}

DEFAULT_REPLY_RULES = [
    ("发货说明", "shipping", "发货", "一般当天安排发货，具体以聊天确认时间为准。", 1),
    ("砍价回复", "bargain", "便宜", "价格已经尽量压低了，诚心要的话可以小刀一点。", 1),
    ("成色说明", "condition", "成色", "商品成色会按实物如实描述，细节也可以继续问我。", 1),
    ("售后说明", "after_sales", "售后", "签收后如有明显问题请第一时间联系，我会积极沟通处理。", 1),
]


@contextmanager
def get_connection() -> sqlite3.Connection:
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    try:
        yield connection
        connection.commit()
    finally:
        connection.close()


def get_state(connection: sqlite3.Connection, key: str, default: str = "") -> str:
    row = connection.execute(
        "SELECT state_value FROM app_state WHERE state_key = ?",
        (key,),
    ).fetchone()
    if row:
        return str(row["state_value"])
    return default


def set_state(connection: sqlite3.Connection, key: str, value: str) -> None:
    connection.execute(
        """
        INSERT INTO app_state (state_key, state_value, update_time)
        VALUES (?, ?, CURRENT_TIMESTAMP)
        ON CONFLICT(state_key) DO UPDATE SET
            state_value = excluded.state_value,
            update_time = CURRENT_TIMESTAMP
        """,
        (key, value),
    )


def increment_state(connection: sqlite3.Connection, key: str, amount: float) -> float:
    current = float(get_state(connection, key, "0") or 0)
    updated = current + amount
    set_state(connection, key, str(updated))
    return updated


def get_vip_type(connection: sqlite3.Connection) -> int:
    row = connection.execute(
        "SELECT vip_type FROM user ORDER BY id ASC LIMIT 1"
    ).fetchone()
    if row is not None:
        return int(row["vip_type"])
    fallback = get_state(connection, "vip_type", "0")
    return int(fallback or 0)


def sync_vip_state(connection: sqlite3.Connection) -> None:
    set_state(connection, "vip_type", str(get_vip_type(connection)))


def reset_daily_quota_if_needed(connection: sqlite3.Connection, usage_key: str, date_key: str) -> None:
    today = date.today().isoformat()
    stored_date = get_state(connection, date_key, "")
    if stored_date == today:
        return
    set_state(connection, usage_key, "0")
    set_state(connection, date_key, today)


def ensure_daily_quotas(connection: sqlite3.Connection) -> None:
    for usage_key, date_key in QUOTA_STATE_GROUPS:
        reset_daily_quota_if_needed(connection, usage_key, date_key)


def cooldown_key_for_category(category: str) -> str:
    return f"product_last_refresh_at:{category.strip()}"


def ensure_default_user(connection: sqlite3.Connection) -> None:
    row = connection.execute("SELECT COUNT(*) AS total FROM user").fetchone()
    if row and row["total"] == 0:
        connection.execute(
            """
            INSERT INTO user (phone, vip_type)
            VALUES (?, ?)
            """,
            ("demo-user", 0),
        )


def ensure_default_state(connection: sqlite3.Connection) -> None:
    for key, value in DEFAULT_APP_STATE.items():
        connection.execute(
            """
            INSERT INTO app_state (state_key, state_value)
            VALUES (?, ?)
            ON CONFLICT(state_key) DO NOTHING
            """,
            (key, value),
        )


def ensure_default_reply_rules(connection: sqlite3.Connection) -> None:
    row = connection.execute("SELECT COUNT(*) AS total FROM reply_rule").fetchone()
    if row and row["total"] > 0:
        return
    connection.executemany(
        """
        INSERT INTO reply_rule (name, intent, trigger_keyword, reply_template, enabled)
        VALUES (?, ?, ?, ?, ?)
        """,
        DEFAULT_REPLY_RULES,
    )


def ensure_column(connection: sqlite3.Connection, table_name: str, column_name: str, definition: str) -> None:
    rows = connection.execute(f"PRAGMA table_info({table_name})").fetchall()
    existing_columns = {row[1] for row in rows}
    if column_name in existing_columns:
        return
    connection.execute(f"ALTER TABLE {table_name} ADD COLUMN {column_name} {definition}")


def init_db() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    with get_connection() as connection:
        connection.executescript(SCHEMA_SQL)
        ensure_column(connection, "product_data", "score_label", "VARCHAR(20) DEFAULT '观望'")
        ensure_column(connection, "chat_record", "intent", "VARCHAR(30) DEFAULT 'general'")
        ensure_column(connection, "chat_record", "reason", "TEXT DEFAULT ''")
        ensure_default_user(connection)
        ensure_default_state(connection)
        ensure_default_reply_rules(connection)
        sync_vip_state(connection)
        ensure_daily_quotas(connection)
