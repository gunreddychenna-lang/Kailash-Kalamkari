"""Kailash Kalamkari — local catalogue export without Supabase.

The checked-in backup is NOT automatically refreshed. Google Merchant data
should be reviewed before marketing, because stock may be stale.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BACKUP_FILE = ROOT / 'catalog-backup.json'
MIN_ACTIVE_PRODUCTS = 100


def fetch_catalog():
    rows = json.loads(BACKUP_FILE.read_text(encoding='utf-8-sig'))
    if not isinstance(rows, list) or len(rows) < MIN_ACTIVE_PRODUCTS:
        raise RuntimeError('Local catalogue backup missing or incomplete')
    seen = set()
    for row in rows:
        if not isinstance(row, dict):
            raise RuntimeError('Invalid row in catalogue backup')
        code = str(row.get('code') or '').strip()
        if not code or code in seen:
            raise RuntimeError('Duplicate / missing catalogue SKU')
        seen.add(code)
    return rows


def save_backup(rows):
    # The backup is the data SOURCE in temporary mode. Never overwrite itself.
    if not isinstance(rows, list) or len(rows) < MIN_ACTIVE_PRODUCTS:
        raise RuntimeError('Refusing to rewrite local catalogue backup')
    return BACKUP_FILE


def is_active(row):
    try:
        return row.get('is_available') is True and float(row.get('qty') or 0) > 0
    except (ValueError, TypeError, AttributeError):
        return False

if __name__ == '__main__':
    products = fetch_catalog()
    print('Local catalogue records:',len(products))
    print('Active-at-last-snapshot:',sum(is_active(p) for p in products))
    print('WARNING: stock and prices are NOT verified live')
