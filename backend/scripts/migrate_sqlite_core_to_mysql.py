# 用途：将 SQLite 中的核心业务数据迁移到 MySQL。
# 命名原因：migrate 表示迁移脚本，sqlite_core_to_mysql 明确来源、范围和目标。
import os
import sqlite3
import sys
from pathlib import Path


BACKEND_DIR = Path(__file__).resolve().parents[1]
SQLITE_DB = BACKEND_DIR / "aitestflow.db"
sys.path.insert(0, str(BACKEND_DIR))

os.environ.setdefault("DB_BACKEND", "mysql")
os.environ.setdefault("MYSQL_HOST", "127.0.0.1")
os.environ.setdefault("MYSQL_PORT", "3306")
os.environ.setdefault("MYSQL_DATABASE", "aitestflow")
os.environ.setdefault("MYSQL_USER", "aitestflow_user")
os.environ.setdefault("MYSQL_PASSWORD", "AITestFlow@local2026")
os.environ.setdefault("AITESTFLOW_SEED_DEMO_DATA", "false")

from app.database.session import get_connection, initialize_database  # noqa: E402


CORE_TABLES = [
    "comments",
    "bug_regression_runs",
    "bugs",
    "test_cases",
    "requirements",
    "modules",
    "iterations",
    "products",
    "projects",
    "users",
]

MIGRATION_TABLES = [
    "users",
    "projects",
    "products",
    "iterations",
    "modules",
    "requirements",
    "test_cases",
    "bugs",
    "bug_regression_runs",
    "comments",
]


def main() -> None:
    if not SQLITE_DB.exists():
        raise SystemExit(f"SQLite database not found: {SQLITE_DB}")

    initialize_database()
    source = sqlite3.connect(SQLITE_DB)
    source.row_factory = sqlite3.Row

    counts: dict[str, int] = {}
    with get_connection() as target:
        for table in CORE_TABLES:
            target.execute(f"DELETE FROM {table}")

        for table in MIGRATION_TABLES:
            rows = _read_rows(source, table)
            if not rows:
                counts[table] = 0
                continue
            columns = list(rows[0].keys())
            placeholders = ", ".join(["?"] * len(columns))
            column_sql = ", ".join(f"`{column}`" if column == "key" else column for column in columns)
            sql = f"INSERT INTO {table} ({column_sql}) VALUES ({placeholders})"
            target.executemany(sql, [tuple(row[column] for column in columns) for row in rows])
            counts[table] = len(rows)
        target.commit()

    print("Core data migrated from SQLite to MySQL:")
    for table in MIGRATION_TABLES:
        print(f"- {table}: {counts.get(table, 0)}")


def _read_rows(source: sqlite3.Connection, table: str) -> list[sqlite3.Row]:
    if table == "comments":
        return source.execute(
            "SELECT * FROM comments WHERE entity_type IN ('requirement', 'bug') ORDER BY id"
        ).fetchall()
    return source.execute(f"SELECT * FROM {table} ORDER BY id").fetchall()


if __name__ == "__main__":
    main()
