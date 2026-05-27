# 用途：提供项目通用资源的增删改查辅助逻辑。
# 命名原因：crud 是 Create/Read/Update/Delete 的行业通用缩写。
from typing import Any

from fastapi import HTTPException

from app.database.session import dict_from_row, dicts_from_rows, get_connection


TABLE_FIELDS = {
    "products": ["name", "version", "owner", "status", "description"],
    "iterations": ["product_id", "name", "version", "owner", "start_date", "end_date", "status", "goal"],
    "modules": ["product_id", "name", "owner", "status", "description"],
    "projects": ["name", "description", "status"],
    "requirements": ["title", "priority", "module", "description", "status", "iteration_id", "module_id", "owner", "acceptance_criteria", "risk_score"],
    "test_cases": ["title", "precondition", "steps", "expected_result", "priority", "status", "requirement_id", "case_type", "review_status", "module_id", "iteration_id"],
    "bugs": ["title", "description", "severity", "status", "assignee", "requirement_id", "test_case_id", "iteration_id", "environment", "reopen_count", "fix_version"],
}


def list_items(table: str) -> list[dict[str, Any]]:
    with get_connection() as conn:
        rows = conn.execute(f"SELECT * FROM {table} ORDER BY id DESC").fetchall()
        return dicts_from_rows(rows)


def get_item(table: str, item_id: int) -> dict[str, Any]:
    with get_connection() as conn:
        row = conn.execute(f"SELECT * FROM {table} WHERE id = ?", (item_id,)).fetchone()
        item = dict_from_row(row)
        if not item:
            raise HTTPException(status_code=404, detail=f"{table} item not found")
        return item


def create_item(table: str, payload: dict[str, Any]) -> dict[str, Any]:
    fields = TABLE_FIELDS[table]
    values = [payload[field] for field in fields]
    placeholders = ", ".join(["?"] * len(fields))
    columns = ", ".join(fields)
    with get_connection() as conn:
        cursor = conn.execute(
            f"INSERT INTO {table} ({columns}) VALUES ({placeholders})",
            values,
        )
        conn.commit()
        return get_item(table, cursor.lastrowid)


def update_item(table: str, item_id: int, payload: dict[str, Any]) -> dict[str, Any]:
    get_item(table, item_id)
    fields = TABLE_FIELDS[table]
    assignments = ", ".join([f"{field} = ?" for field in fields])
    values = [payload[field] for field in fields]
    with get_connection() as conn:
        conn.execute(
            f"UPDATE {table} SET {assignments} WHERE id = ?",
            [*values, item_id],
        )
        conn.commit()
    return get_item(table, item_id)


def delete_item(table: str, item_id: int) -> dict[str, Any]:
    get_item(table, item_id)
    with get_connection() as conn:
        conn.execute(f"DELETE FROM {table} WHERE id = ?", (item_id,))
        conn.commit()
    return {"deleted": True, "id": item_id}
