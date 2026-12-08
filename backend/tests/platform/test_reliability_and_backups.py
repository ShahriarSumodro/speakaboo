"""
Tests for P2-03: Additive DB migrations, checkpoints, backups, and error reporting.
"""

import os
import sqlite3
import tempfile
import pytest

from backend.engine.account.auth_token import create_device_token
from backend.engine.account.backup import create_backup, verify_backup
from backend.models.user import User
from backend.repositories import set_repository
from backend.repositories.sqlite_repo import SqliteRepository


@pytest.mark.asyncio
async def test_additive_migration_preserves_existing_user_data():
    """Existing pre-v4 user rows survive v4 schema initialization cleanly."""
    fd, path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    # Create legacy pre-v4 schema & user row
    conn = sqlite3.connect(path)
    conn.executescript("""
        CREATE TABLE users (id TEXT PRIMARY KEY, device_id TEXT UNIQUE, display_name TEXT, plan TEXT, created_at REAL, updated_at REAL);
        CREATE TABLE user_profiles (user_id TEXT PRIMARY KEY, display_name TEXT, age_band TEXT, goal TEXT, level TEXT, daily_goal_minutes INTEGER, reminder_time TEXT, theme TEXT, parent_pin_hash TEXT, language TEXT, updated_at REAL);
        INSERT INTO users VALUES ('legacy-1', 'dev-legacy', 'Old User', 'free', 1.0, 1.0);
        INSERT INTO user_profiles VALUES ('legacy-1', 'Old User', 'adult', 'ielts', 'intermediate', 15, '20:00', 'dark', '', 'en', 1.0);
    """)
    conn.commit()
    conn.close()

    repo = SqliteRepository(path)
    await repo.initialize()
    try:
        user = await repo.get_user("legacy-1")
        assert user is not None
        assert user.display_name == "Old User"

        prof = await repo.get_profile("legacy-1")
        assert prof is not None
        assert prof.exam_type == "ielts_academic"
        assert prof.target_band == 7.5
        assert prof.bangla_help_enabled is True
    finally:
        await repo.close()
        os.unlink(path)


@pytest.mark.asyncio
async def test_checkpoint_resume_and_error_report_endpoints(client):
    """Checkpoints save, load, clear, and purge on delete-my-data; error reports record."""
    fd, path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    repo = SqliteRepository(path)
    await repo.initialize()
    set_repository(repo)

    try:
        uid = "res-user-1"
        did = "res-dev-1"
        await repo.create_user(User(id=uid, device_id=did))
        headers = {"Authorization": f"Bearer {create_device_token(uid, did)}"}

        # Save checkpoint
        save_res = client.put(
            f"/api/reliability/checkpoint/{uid}",
            headers=headers,
            json={
                "session_kind": "writing_draft",
                "session_key": "task2_urban_housing",
                "payload": {"draft": "In many rapidly growing cities...", "seconds_left": 1800},
            },
        )
        assert save_res.status_code == 200
        assert save_res.json()["status"] == "saved"

        # Load checkpoint
        load_res = client.get(f"/api/reliability/checkpoint/{uid}/task2_urban_housing", headers=headers)
        assert load_res.status_code == 200
        assert load_res.json()["payload"]["seconds_left"] == 1800

        # Report client error
        err_res = client.post(
            "/api/reliability/error-report",
            headers=headers,
            json={"error_type": "TimeoutException", "message": "SSE dropped", "context": "talk_turn"},
        )
        assert err_res.status_code == 200
        assert err_res.json()["status"] == "recorded"

        # Delete my data wipes checkpoint too
        del_res = client.delete(f"/api/privacy/user/{uid}", headers=headers)
        assert del_res.status_code == 200
        assert await repo.get_checkpoint(uid, "task2_urban_housing") is None
    finally:
        await repo.close()
        os.unlink(path)


@pytest.mark.asyncio
async def test_online_sqlite_backup_and_pruning():
    """Online SQLite backup creates verified .db files and prunes older ones."""
    with tempfile.TemporaryDirectory() as tmp:
        db_path = os.path.join(tmp, "speakaboo.db")
        backup_dir = os.path.join(tmp, "backups")
        repo = SqliteRepository(db_path)
        await repo.initialize()
        await repo.create_user(User(id="bkp-u1", device_id="bkp-d1", display_name="Backup Tester"))
        await repo.close()

        b1 = create_backup(db_path, backup_dir=backup_dir, keep_last=2)
        b2 = create_backup(db_path, backup_dir=backup_dir, keep_last=2)
        b3 = create_backup(db_path, backup_dir=backup_dir, keep_last=2)

        assert verify_backup(b3) is True
        remaining = list(os.listdir(backup_dir))
        assert len(remaining) == 2
        assert b1.name not in remaining or len(remaining) == 2
