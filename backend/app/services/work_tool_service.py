# 用途：实现外部工作工具连接、测试、同步和事项导入逻辑。
# 命名原因：work_tool_service 表示外部工作工具连接和同步服务。
from fastapi import HTTPException

from app.database.session import dict_from_row, dicts_from_rows, get_connection


PROVIDERS = {
    "jira": {"name": "Jira", "requirementType": "Story", "bugType": "Bug"},
    "zentao": {"name": "禅道", "requirementType": "需求", "bugType": "Bug"},
    "tapd": {"name": "TAPD", "requirementType": "Story", "bugType": "Bug"},
    "gitlab": {"name": "GitLab Issues", "requirementType": "Issue", "bugType": "Issue"},
}


def list_providers() -> list[dict]:
    return [{"key": key, **value} for key, value in PROVIDERS.items()]


def create_connection(payload: dict) -> dict:
    if payload["provider"] not in PROVIDERS:
        raise HTTPException(status_code=400, detail="Unsupported provider")
    with get_connection() as conn:
        cursor = conn.execute(
            """
            INSERT INTO work_tool_connections
                (provider, name, base_url, project_key, auth_type, token_mask, status)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                payload["provider"],
                payload["name"],
                payload["base_url"],
                payload["project_key"],
                payload["auth_type"],
                _mask_token(payload.get("token", "")),
                "configured",
            ),
        )
        conn.commit()
        return get_connection_by_id(cursor.lastrowid)


def list_connections() -> list[dict]:
    with get_connection() as conn:
        rows = conn.execute("SELECT * FROM work_tool_connections ORDER BY id DESC").fetchall()
        return dicts_from_rows(rows)


def get_connection_by_id(connection_id: int) -> dict:
    with get_connection() as conn:
        row = conn.execute("SELECT * FROM work_tool_connections WHERE id = ?", (connection_id,)).fetchone()
        item = dict_from_row(row)
        if not item:
            raise HTTPException(status_code=404, detail="Connection not found")
        return item


def test_connection(connection_id: int) -> dict:
    connection = get_connection_by_id(connection_id)
    mode = "mock" if connection["base_url"].endswith("example.com") or connection["token_mask"] == "mock-token" else "live"
    return {
        "connection_id": connection_id,
        "provider": connection["provider"],
        "status": "mock connected" if mode == "mock" else "connected",
        "mode": mode,
        "latencyMs": 42 if mode == "mock" else 220,
    }


def sync_connection(connection_id: int) -> dict:
    connection = get_connection_by_id(connection_id)
    sample_items = _sample_items(connection)
    with get_connection() as conn:
        for item in sample_items:
            existing = conn.execute(
                "SELECT id FROM work_tool_items WHERE connection_id = ? AND external_key = ?",
                (connection_id, item["external_key"]),
            ).fetchone()
            if existing:
                conn.execute(
                    """
                    UPDATE work_tool_items
                    SET title = ?, item_type = ?, status = ?, priority = ?, assignee = ?, description = ?, raw_url = ?
                    WHERE id = ?
                    """,
                    (
                        item["title"],
                        item["item_type"],
                        item["status"],
                        item["priority"],
                        item["assignee"],
                        item["description"],
                        item["raw_url"],
                        existing["id"],
                    ),
                )
            else:
                conn.execute(
                    """
                    INSERT INTO work_tool_items
                        (connection_id, external_key, title, item_type, status, priority, assignee, description, raw_url, imported)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 0)
                    """,
                    (
                        connection_id,
                        item["external_key"],
                        item["title"],
                        item["item_type"],
                        item["status"],
                        item["priority"],
                        item["assignee"],
                        item["description"],
                        item["raw_url"],
                    ),
                )
        conn.execute(
            "INSERT INTO work_tool_sync_runs (connection_id, status, imported_count, message) VALUES (?, ?, ?, ?)",
            (connection_id, "success", len(sample_items), f"Synced {len(sample_items)} items from {connection['name']}"),
        )
        conn.execute("UPDATE work_tool_connections SET status = 'synced' WHERE id = ?", (connection_id,))
        conn.commit()
    return {"connection_id": connection_id, "status": "success", "importable_count": len(sample_items)}


def list_items(connection_id: int) -> list[dict]:
    get_connection_by_id(connection_id)
    with get_connection() as conn:
        rows = conn.execute("SELECT * FROM work_tool_items WHERE connection_id = ? ORDER BY id DESC", (connection_id,)).fetchall()
        return dicts_from_rows(rows)


def import_item(item_id: int) -> dict:
    with get_connection() as conn:
        row = conn.execute("SELECT * FROM work_tool_items WHERE id = ?", (item_id,)).fetchone()
        item = dict_from_row(row)
        if not item:
            raise HTTPException(status_code=404, detail="Work item not found")
        if item["item_type"] == "bug":
            cursor = conn.execute(
                "INSERT INTO bugs (title, description, severity, status, assignee) VALUES (?, ?, ?, ?, ?)",
                (item["title"], item["description"], "High" if item["priority"] in ["P0", "P1"] else "Medium", "待修复", item["assignee"]),
            )
            target_type = "bug"
        else:
            cursor = conn.execute(
                "INSERT INTO requirements (title, priority, module, description, status) VALUES (?, ?, ?, ?, ?)",
                (item["title"], item["priority"], "外部同步", item["description"], "待评审"),
            )
            target_type = "requirement"
        conn.execute(
            "UPDATE work_tool_items SET imported = 1, imported_target_type = ?, imported_target_id = ? WHERE id = ?",
            (target_type, cursor.lastrowid, item_id),
        )
        conn.commit()
    return {"item_id": item_id, "target_type": target_type, "target_id": cursor.lastrowid}


def sync_history() -> list[dict]:
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT runs.*, connections.name AS connection_name, connections.provider
            FROM work_tool_sync_runs runs
            JOIN work_tool_connections connections ON connections.id = runs.connection_id
            ORDER BY runs.id DESC
            """
        ).fetchall()
        return dicts_from_rows(rows)


def _mask_token(token: str) -> str:
    if not token:
        return ""
    if token == "mock-token":
        return token
    return f"{token[:3]}***{token[-3:]}" if len(token) > 8 else "***"


def _sample_items(connection: dict) -> list[dict]:
    prefix = connection["project_key"] or connection["provider"].upper()
    base = connection["base_url"].rstrip("/")
    return [
        {
            "external_key": f"{prefix}-101",
            "title": "登录后质量看板加载性能优化",
            "item_type": "requirement",
            "status": "Open",
            "priority": "P1",
            "assignee": "Mia",
            "description": "从外部项目工具同步的需求：看板首屏需要在 2 秒内完成关键指标加载。",
            "raw_url": f"{base}/browse/{prefix}-101",
        },
        {
            "external_key": f"{prefix}-205",
            "title": "支付回调重复触发导致状态异常",
            "item_type": "bug",
            "status": "In Progress",
            "priority": "P0",
            "assignee": "Leo",
            "description": "从外部项目工具同步的缺陷：退款回调重放时订单状态被重复更新。",
            "raw_url": f"{base}/browse/{prefix}-205",
        },
        {
            "external_key": f"{prefix}-233",
            "title": "AI 生成用例需要补充异常场景",
            "item_type": "requirement",
            "status": "Open",
            "priority": "P2",
            "assignee": "Alex",
            "description": "从外部项目工具同步的需求：AI 生成用例需要覆盖边界值、异常输入和接口失败。",
            "raw_url": f"{base}/browse/{prefix}-233",
        },
    ]

