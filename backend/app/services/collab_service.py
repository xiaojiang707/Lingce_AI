# 用途：实现协作频道、告警规则、审批和消息发送逻辑。
# 命名原因：collab_service 表示协作模块的业务服务。
from fastapi import HTTPException

from app.database.session import dict_from_row, dicts_from_rows, get_connection


SUPPORTED_PROVIDERS = [
    {"key": "wechat-work", "name": "企业微信", "message_type": "markdown"},
    {"key": "feishu", "name": "飞书", "message_type": "interactive"},
    {"key": "dingtalk", "name": "钉钉", "message_type": "markdown"},
    {"key": "slack", "name": "Slack", "message_type": "blocks"},
    {"key": "teams", "name": "Microsoft Teams", "message_type": "card"},
]


def providers() -> list[dict]:
    return SUPPORTED_PROVIDERS


def create_channel(payload: dict) -> dict:
    with get_connection() as conn:
        cursor = conn.execute(
            """
            INSERT INTO collab_channels
                (provider, name, webhook_url, secret_mask, status)
            VALUES (?, ?, ?, ?, ?)
            """,
            (payload["provider"], payload["name"], payload["webhook_url"], _mask_secret(payload.get("secret", "")), payload["status"]),
        )
        conn.commit()
        return get_channel(cursor.lastrowid)


def list_channels() -> list[dict]:
    with get_connection() as conn:
        rows = conn.execute("SELECT * FROM collab_channels ORDER BY id DESC").fetchall()
        return dicts_from_rows(rows)


def get_channel(channel_id: int) -> dict:
    with get_connection() as conn:
        row = conn.execute("SELECT * FROM collab_channels WHERE id = ?", (channel_id,)).fetchone()
        item = dict_from_row(row)
        if not item:
            raise HTTPException(status_code=404, detail="Channel not found")
        return item


def test_channel(channel_id: int, actor: dict) -> dict:
    channel = get_channel(channel_id)
    mode = _send_mode(channel)
    message = _record_message(channel_id, "测试通知", f"{actor['name']} 触发了 {channel['name']} 测试消息。", mode)
    return {"channel_id": channel_id, "status": "mock sent" if mode == "mock" else "sent", "message_id": message["id"], "mode": mode}


def create_alert_rule(payload: dict) -> dict:
    get_channel(payload["channel_id"])
    with get_connection() as conn:
        cursor = conn.execute(
            """
            INSERT INTO collab_alert_rules
                (name, event_type, channel_id, severity, enabled)
            VALUES (?, ?, ?, ?, ?)
            """,
            (payload["name"], payload["event_type"], payload["channel_id"], payload["severity"], 1 if payload["enabled"] else 0),
        )
        conn.commit()
        row = conn.execute("SELECT * FROM collab_alert_rules WHERE id = ?", (cursor.lastrowid,)).fetchone()
        return dict_from_row(row)


def list_alert_rules() -> list[dict]:
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT rules.*, channels.name AS channel_name, channels.provider
            FROM collab_alert_rules rules
            JOIN collab_channels channels ON channels.id = rules.channel_id
            ORDER BY rules.id DESC
            """
        ).fetchall()
        return dicts_from_rows(rows)


def send_daily_report(payload: dict, actor: dict) -> dict:
    channel = get_channel(payload["channel_id"])
    mode = _send_mode(channel)
    content = f"{payload['content']}\n\n发送人：{actor['name']}"
    message = _record_message(payload["channel_id"], payload["title"], content, mode)
    return {"status": "mock sent" if mode == "mock" else "sent", "message_id": message["id"], "mode": mode}


def create_approval(payload: dict, actor: dict) -> dict:
    with get_connection() as conn:
        cursor = conn.execute(
            """
            INSERT INTO collab_approvals
                (title, description, requester, approver, status)
            VALUES (?, ?, ?, ?, ?)
            """,
            (payload["title"], payload["description"], actor["name"], payload["approver"], payload["status"]),
        )
        conn.commit()
        row = conn.execute("SELECT * FROM collab_approvals WHERE id = ?", (cursor.lastrowid,)).fetchone()
        return dict_from_row(row)


def list_approvals() -> list[dict]:
    with get_connection() as conn:
        rows = conn.execute("SELECT * FROM collab_approvals ORDER BY id DESC").fetchall()
        return dicts_from_rows(rows)


def decide_approval(approval_id: int, decision: str, actor: dict) -> dict:
    if decision not in ["approved", "rejected"]:
        raise HTTPException(status_code=400, detail="Decision must be approved or rejected")
    with get_connection() as conn:
        conn.execute(
            "UPDATE collab_approvals SET status = ?, approver = ? WHERE id = ?",
            (decision, actor["name"], approval_id),
        )
        conn.commit()
        row = conn.execute("SELECT * FROM collab_approvals WHERE id = ?", (approval_id,)).fetchone()
        item = dict_from_row(row)
        if not item:
            raise HTTPException(status_code=404, detail="Approval not found")
        return item


def list_messages() -> list[dict]:
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT messages.*, channels.name AS channel_name, channels.provider
            FROM collab_messages messages
            JOIN collab_channels channels ON channels.id = messages.channel_id
            ORDER BY messages.id DESC
            """
        ).fetchall()
        return dicts_from_rows(rows)


def _record_message(channel_id: int, title: str, content: str, mode: str) -> dict:
    with get_connection() as conn:
        cursor = conn.execute(
            "INSERT INTO collab_messages (channel_id, title, content, send_status, mode) VALUES (?, ?, ?, ?, ?)",
            (channel_id, title, content, "success", mode),
        )
        conn.execute(
            "INSERT INTO notifications (title, content, tone, read) VALUES (?, ?, ?, 0)",
            ("企业通知已发送", title, "green"),
        )
        conn.commit()
        row = conn.execute("SELECT * FROM collab_messages WHERE id = ?", (cursor.lastrowid,)).fetchone()
        return dict_from_row(row)


def _send_mode(channel: dict) -> str:
    return "mock" if "mock" in channel["webhook_url"] or "example" in channel["webhook_url"] else "live"


def _mask_secret(secret: str) -> str:
    if not secret:
        return ""
    if secret == "mock-secret":
        return secret
    return f"{secret[:3]}***{secret[-3:]}" if len(secret) > 8 else "***"

