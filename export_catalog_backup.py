"""Kailash Kalamkari — live Apps Script catalogue export without Supabase.

Fetches active products directly from the Google Apps Script Web App feed
(backed live by Google Drive Stores C & D), stripping any legacy Supabase URLs.
"""
import json
import os
from pathlib import Path
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent
BACKUP_FILE = ROOT / "catalog-backup.json"
DEFAULT_CATALOG_API_URL = (
    "https://script.google.com/macros/s/"
    "AKfycbxHFF1o5vIjC6fV7hVgoupP5UmYpmV0JOOgzWDwuDLpogTQaSbeS9ThffU0sSl5gS3AmQ/exec"
)
MIN_ACTIVE_PRODUCTS = 100

LEGACY_SUPABASE_KEYS = (
    "archived_image_path",
    "archived_image_url",
    "image_archived_at",
)


def _strip_supabase_fields(row):
    cleaned = {k: v for k, v in row.items() if k not in LEGACY_SUPABASE_KEYS}
    return cleaned


def fetch_catalog():
    api_url = os.environ.get("APPS_SCRIPT_CATALOG_URL", DEFAULT_CATALOG_API_URL).strip()
    req = Request(api_url, headers={"User-Agent": "KailashKalamkariFeed/2.0"})
    with urlopen(req, timeout=60) as resp:
        rows = json.loads(resp.read().decode("utf-8-sig"))

    if not isinstance(rows, list) or len(rows) < MIN_ACTIVE_PRODUCTS:
        raise RuntimeError("Live Apps Script catalogue missing or incomplete")

    seen = set()
    cleaned_rows = []
    for row in rows:
        if not isinstance(row, dict):
            raise RuntimeError("Invalid row in live catalogue")
        code = str(row.get("code") or "").strip()
        if not code or code in seen:
            raise RuntimeError(f"Duplicate or missing catalogue SKU: {code!r}")
        seen.add(code)
        cleaned_rows.append(_strip_supabase_fields(row))

    return cleaned_rows


def save_backup(rows):
    if not isinstance(rows, list) or len(rows) < MIN_ACTIVE_PRODUCTS:
        raise RuntimeError("Refusing to write incomplete catalogue backup")
    cleaned = [_strip_supabase_fields(r) for r in rows if isinstance(r, dict)]
    BACKUP_FILE.write_text(
        json.dumps(cleaned, ensure_ascii=False, separators=(",", ":")),
        encoding="utf-8",
    )
    return BACKUP_FILE


def is_active(row):
    try:
        return row.get("is_available") is True and float(row.get("qty") or 0) > 0
    except (ValueError, TypeError, AttributeError):
        return False


if __name__ == "__main__":
    products = fetch_catalog()
    saved_path = save_backup(products)
    print("Live catalogue records:", len(products))
    print("Active products:", sum(is_active(p) for p in products))
    print("Saved Supabase-free snapshot to:", saved_path)