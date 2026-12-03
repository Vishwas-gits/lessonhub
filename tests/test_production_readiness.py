import sqlite3

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.exc import SQLAlchemyError

import backend.main as main_module
from backend.config import Settings, validate_production_settings
from backend.main import app
from scripts.backup_sqlite import create_database_backup
from scripts.restore_sqlite import create_restore_candidate


def valid_production_settings(**overrides):
    values = {
        "APP_ENV": "production",
        "AUTH_SECRET_KEY": "secure-production-signing-key-with-adequate-length",
        "CORS_ORIGINS": "https://lessonhub.example",
        "SESSION_COOKIE_SECURE": True,
        "SQLITE_DB_PATH": "/data/lessonfoundry.db",
        "LLM_PROVIDER": "groq",
        "GROQ_API_KEY": "production-groq-api-key",
    }
    values.update(overrides)
    return Settings(_env_file=None, **values)


def test_production_configuration_accepts_explicit_secure_settings():
    validate_production_settings(valid_production_settings())


@pytest.mark.parametrize(
    ("overrides", "error"),
    [
        ({"AUTH_SECRET_KEY": "generate_a_random_secret_at_least_32_characters_long"}, "AUTH_SECRET_KEY"),
        ({"SESSION_COOKIE_SECURE": False}, "SESSION_COOKIE_SECURE"),
        ({"CORS_ORIGINS": "http://lessonhub.example"}, "HTTPS origin"),
        ({"SQLITE_DB_PATH": "lessonfoundry.db"}, "absolute path"),
        ({"GROQ_API_KEY": "your_groq_api_key_here"}, "GROQ_API_KEY"),
    ],
)
def test_production_configuration_rejects_unsafe_values(overrides, error):
    with pytest.raises(RuntimeError, match=error):
        validate_production_settings(valid_production_settings(**overrides))


def test_liveness_and_readiness_report_database_availability(monkeypatch):
    class UnavailableDatabase:
        def connect(self):
            raise SQLAlchemyError("private database connection detail")

    with TestClient(app) as client:
        monkeypatch.setattr(main_module, "engine", UnavailableDatabase())
        live = client.get("/health/live")
        ready = client.get("/health/ready")

    assert live.status_code == 200
    assert live.json() == {"status": "ok"}
    assert ready.status_code == 503
    assert ready.json() == {"detail": "Database is unavailable."}
    assert "private database connection detail" not in ready.text


def test_sqlite_backup_is_consistent_and_restorable(tmp_path):
    source = tmp_path / "lessonfoundry.db"
    destination = tmp_path / "backups" / "lessonfoundry-backup.sqlite3"
    with sqlite3.connect(source) as connection:
        connection.execute("CREATE TABLE sample (value TEXT NOT NULL)")
        connection.execute("INSERT INTO sample (value) VALUES ('persisted')")

    created = create_database_backup(source, destination)

    assert created == destination.resolve()
    with sqlite3.connect(created) as connection:
        assert connection.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
        assert connection.execute("SELECT value FROM sample").fetchone()[0] == "persisted"


def test_sqlite_backup_rejects_missing_or_overwriting_paths(tmp_path):
    source = tmp_path / "lessonfoundry.db"
    with sqlite3.connect(source):
        pass

    with pytest.raises(ValueError, match="must differ"):
        create_database_backup(source, source)

    destination = tmp_path / "backup.sqlite3"
    destination.write_text("existing", encoding="utf-8")
    with pytest.raises(FileExistsError, match="already exists"):
        create_database_backup(source, destination)

    with pytest.raises(FileNotFoundError, match="does not exist"):
        create_database_backup(tmp_path / "missing.db", tmp_path / "missing-backup.db")


def test_restore_creates_a_verified_candidate_without_replacing_backup(tmp_path):
    source = tmp_path / "lessonfoundry.db"
    backup = tmp_path / "backup.sqlite3"
    candidate = tmp_path / "restore-candidate.sqlite3"
    with sqlite3.connect(source) as connection:
        connection.execute("CREATE TABLE sample (value TEXT NOT NULL)")
        connection.execute("INSERT INTO sample (value) VALUES ('recoverable')")
    create_database_backup(source, backup)

    restored = create_restore_candidate(backup, candidate)

    assert restored == candidate.resolve()
    assert backup.exists()
    with sqlite3.connect(restored) as connection:
        assert connection.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
        assert connection.execute("SELECT value FROM sample").fetchone()[0] == "recoverable"
    with pytest.raises(FileExistsError, match="already exists"):
        create_restore_candidate(backup, candidate)
