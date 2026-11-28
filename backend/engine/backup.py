"""
Safe online SQLite backup & integrity verification utility for Speakaboo.

Uses sqlite3.Connection.backup() so WAL-mode live databases can be backed up
safely without dropping writes or corrupting data.
"""

import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional


def create_backup(
    source_db_path: str | Path,
    backup_dir: Optional[str | Path] = None,
    keep_last: int = 10,
) -> Path:
    """Create an online SQLite backup and verify its integrity."""
    src_path = Path(source_db_path)
    if not src_path.exists():
        raise FileNotFoundError(f"Database file not found: {src_path}")

    dest_dir = Path(backup_dir) if backup_dir else src_path.parent / "backups"
    dest_dir.mkdir(parents=True, exist_ok=True)

    stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S_%f")
    dest_path = dest_dir / f"{src_path.stem}_{stamp}.db"

    src_conn = sqlite3.connect(str(src_path))
    dest_conn = sqlite3.connect(str(dest_path))
    try:
        src_conn.backup(dest_conn)
    finally:
        dest_conn.close()
        src_conn.close()

    if not verify_backup(dest_path):
        raise RuntimeError(f"Backup integrity check failed for {dest_path}")

    prune_old_backups(dest_dir, prefix=f"{src_path.stem}_", keep_last=keep_last)
    return dest_path


def verify_backup(db_path: str | Path) -> bool:
    """Run SQLite PRAGMA integrity_check on a backup file."""
    p = Path(db_path)
    if not p.exists():
        return False
    conn = sqlite3.connect(str(p))
    try:
        row = conn.execute("PRAGMA integrity_check").fetchone()
        return bool(row and row[0] == "ok")
    finally:
        conn.close()


def prune_old_backups(backup_dir: str | Path, prefix: str = "speakaboo_", keep_last: int = 10) -> int:
    """Delete oldest backups beyond keep_last and return count removed."""
    dest_dir = Path(backup_dir)
    if not dest_dir.exists() or keep_last < 1:
        return 0
    files = sorted(dest_dir.glob(f"{prefix}*.db"), key=lambda p: p.stat().st_mtime, reverse=True)
    removed = 0
    for old in files[keep_last:]:
        old.unlink(missing_ok=True)
        removed += 1
    return removed
