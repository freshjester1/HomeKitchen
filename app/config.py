"""Runtime configuration. All installation-specific values come from the environment."""
import json
import os
from pathlib import Path
from urllib.parse import urlparse

BASE_DIR=Path(__file__).resolve().parent
PROJECT_ROOT=BASE_DIR if (BASE_DIR/"VERSION").is_file() else BASE_DIR.parent
VERSION_FILE=PROJECT_ROOT/"VERSION"
WEB_DIR=BASE_DIR/"web"


def members():
    raw = json.loads(os.environ.get("KITCHEN_MEMBERS", "{}"))
    if not isinstance(raw, dict):
        raise ValueError("KITCHEN_MEMBERS must be a JSON object")
    result = {}
    for key, name in raw.items():
        if not key.isdecimal() or int(key) <= 0 or not isinstance(name, str) or not name.strip():
            raise ValueError("Invalid member ID or display name")
        result[int(key)] = name.strip()[:80]
    if len(result) > 12 or len(set(result.values())) != len(result):
        raise ValueError("Use up to 12 members with unique display names")
    return result


def owner_id():
    value = os.environ.get("KITCHEN_OWNER_ID", "")
    return int(value) if value.isdecimal() else None


def people_count():
    value = int(os.environ.get("KITCHEN_PEOPLE", "2"))
    if not 1 <= value <= 12:
        raise ValueError("KITCHEN_PEOPLE must be between 1 and 12")
    return value


def currency():
    value=os.environ.get('KITCHEN_CURRENCY','₽').strip()
    if not value or len(value)>8 or any(character in value for character in '\r\n<>'):raise ValueError('KITCHEN_CURRENCY')
    return value


def maximum_budget():
    value=int(os.environ.get('KITCHEN_MAX_BUDGET','15000'))
    if not 1<=value<=1000000:raise ValueError('KITCHEN_MAX_BUDGET')
    return value


def initial_budget():
    value=float(os.environ.get('KITCHEN_DEFAULT_BUDGET','7500'))
    if not 0<=value<=1000000:raise ValueError('KITCHEN_DEFAULT_BUDGET')
    return min(value,maximum_budget())


def validate():
    configured = members()
    if not configured or owner_id() not in configured:
        raise ValueError("Configure KITCHEN_MEMBERS and KITCHEN_OWNER_ID")
    if people_count() < len(configured):
        raise ValueError("KITCHEN_PEOPLE cannot be smaller than the member count")
    url = urlparse(os.environ.get("MINI_APP_URL", ""))
    if url.scheme != "https" or not url.netloc or url.username or url.password or url.path not in ("", "/") or url.query or url.fragment:
        raise ValueError("MINI_APP_URL must be an HTTPS origin")
    if not os.environ.get("TELEGRAM_BOT_TOKEN"):
        raise ValueError("TELEGRAM_BOT_TOKEN is required")
    currency();maximum_budget();initial_budget()


def sync_members(conn):
    configured = members()
    if not configured:
        return
    with conn:
        conn.executemany("INSERT INTO member(id,name) VALUES(?,?) ON CONFLICT(id) DO UPDATE SET name=excluded.name", configured.items())
        placeholders = ",".join("?" for _ in configured)
        conn.execute(f"DELETE FROM member WHERE id NOT IN ({placeholders})", tuple(configured))
