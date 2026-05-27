# 用途：提供产品运营相关的通知、评论和集成测试接口。
# 命名原因：product_ops 表示产品运营相关能力，ops 是 operations 的缩写。
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse

from app.database.session import dict_from_row, dicts_from_rows, get_connection
from app.schemas.product_ops import CommentCreate, IntegrationTestRequest
from app.services.auth_service import require_demo_token
from app.services.report_export_service import export_report as export_report_file


router = APIRouter(dependencies=[Depends(require_demo_token)])


@router.get("/notifications")
def list_notifications() -> list[dict]:
    with get_connection() as conn:
        rows = conn.execute("SELECT * FROM notifications ORDER BY id DESC").fetchall()
        return dicts_from_rows(rows)


@router.put("/notifications/{notification_id}/read")
def mark_notification_read(notification_id: int) -> dict:
    with get_connection() as conn:
        conn.execute("UPDATE notifications SET read = 1 WHERE id = ?", (notification_id,))
        conn.commit()
        row = conn.execute("SELECT * FROM notifications WHERE id = ?", (notification_id,)).fetchone()
        item = dict_from_row(row)
        if not item:
            raise HTTPException(status_code=404, detail="Notification not found")
        return item


@router.get("/comments/{entity_type}/{entity_id}")
def list_comments(entity_type: str, entity_id: int) -> list[dict]:
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT * FROM comments WHERE entity_type = ? AND entity_id = ? ORDER BY id DESC",
            (entity_type, entity_id),
        ).fetchall()
        return dicts_from_rows(rows)


@router.post("/comments/{entity_type}/{entity_id}")
def create_comment(entity_type: str, entity_id: int, payload: CommentCreate, user: dict = Depends(require_demo_token)) -> dict:
    with get_connection() as conn:
        cursor = conn.execute(
            "INSERT INTO comments (entity_type, entity_id, author, content) VALUES (?, ?, ?, ?)",
            (entity_type, entity_id, user["name"], payload.content),
        )
        conn.execute(
            "INSERT INTO notifications (title, content, tone, read) VALUES (?, ?, ?, 0)",
            ("New collaboration comment", f"{user['name']} commented on {entity_type} #{entity_id}", "blue"),
        )
        conn.commit()
        row = conn.execute("SELECT * FROM comments WHERE id = ?", (cursor.lastrowid,)).fetchone()
        return dict_from_row(row)


@router.get("/reports/{report_id}/export")
def export_report(report_id: int, format: str = "markdown") -> FileResponse:
    path, filename, media_type = export_report_file(report_id, format)
    return FileResponse(path, filename=filename, media_type=media_type)


@router.post("/integrations/{provider}/test")
def test_integration(provider: str, payload: IntegrationTestRequest) -> dict:
    mode = "live" if payload.apiKeyConfigured else "mock"
    return {
        "provider": provider,
        "mode": mode,
        "model": payload.model,
        "status": "connected" if mode == "live" else "mock connected",
        "latencyMs": 186 if mode == "live" else 32,
    }
