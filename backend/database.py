from sqlalchemy import create_engine, event
from sqlalchemy.orm import declarative_base, sessionmaker
from backend.config import settings

DATABASE_URL = f"sqlite:///{settings.SQLITE_DB_PATH}"

engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False},
    echo=False
)

# Enable SQLite Write-Ahead Logging (WAL) mode and Foreign Key enforcement
@event.listens_for(engine, "connect")
def set_sqlite_pragma(dbapi_connection, connection_record):
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA journal_mode=WAL;")
    cursor.execute("PRAGMA foreign_keys=ON;")
    cursor.close()

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

def init_db():
    import backend.models # Ensure models are loaded
    Base.metadata.create_all(bind=engine)
    from sqlalchemy import text

    migrations = {
        "quiz_question_versions": {
            "teacher_notes": "TEXT",
            "rationale": "TEXT",
        },
        "learning_packs": {"owner_id": "TEXT"},
        "users": {"student_id": "TEXT"},
        "source_documents": {"owner_id": "TEXT"},
        "objective_contracts": {"owner_id": "TEXT"},
    }

    with engine.begin() as conn:
        conn.execute(text(
            "CREATE TABLE IF NOT EXISTS schema_migrations "
            "(version TEXT PRIMARY KEY, applied_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)"
        ))
        applied = conn.execute(
            text("SELECT 1 FROM schema_migrations WHERE version = :version"),
            {"version": "20261203_resource_ownership"}
        ).first()
        if not applied:
            for table_name, columns in migrations.items():
                existing_columns = {
                    row[1] for row in conn.execute(text(f"PRAGMA table_info({table_name})")).fetchall()
                }
                if not existing_columns:
                    raise RuntimeError(f"Cannot migrate missing database table: {table_name}")
                for column_name, column_type in columns.items():
                    if column_name not in existing_columns:
                        conn.execute(text(
                            f"ALTER TABLE {table_name} ADD COLUMN {column_name} {column_type}"
                        ))

        conn.execute(text(
            "CREATE INDEX IF NOT EXISTS ix_source_documents_owner_id "
            "ON source_documents (owner_id)"
        ))
        conn.execute(text(
            "CREATE INDEX IF NOT EXISTS ix_objective_contracts_owner_id "
            "ON objective_contracts (owner_id)"
        ))
        conn.execute(text(
            "CREATE INDEX IF NOT EXISTS ix_learning_packs_owner_id "
            "ON learning_packs (owner_id)"
        ))
        if not applied:
            conn.execute(
                text("INSERT INTO schema_migrations (version) VALUES (:version)"),
                {"version": "20261203_resource_ownership"}
            )

        class_access_applied = conn.execute(
            text("SELECT 1 FROM schema_migrations WHERE version = :version"),
            {"version": "20261204_class_access"}
        ).first()
        if not class_access_applied:
            for table_name in ("learning_classes", "class_enrollments", "class_pack_assignments"):
                if not conn.execute(text(f"PRAGMA table_info({table_name})")).first():
                    raise RuntimeError(f"Cannot migrate missing database table: {table_name}")
            conn.execute(text(
                "CREATE INDEX IF NOT EXISTS ix_learning_classes_owner_id "
                "ON learning_classes (owner_id)"
            ))
            conn.execute(text(
                "CREATE INDEX IF NOT EXISTS ix_class_enrollments_student_id "
                "ON class_enrollments (student_id)"
            ))
            conn.execute(text(
                "CREATE INDEX IF NOT EXISTS ix_class_pack_assignments_pack_id "
                "ON class_pack_assignments (pack_id)"
            ))
            conn.execute(
                text("INSERT INTO schema_migrations (version) VALUES (:version)"),
                {"version": "20261204_class_access"}
            )

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
