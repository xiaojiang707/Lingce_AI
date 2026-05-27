# 用途：验证产品核心业务闭环和报告导出流程。
# 命名原因：test_ 前缀便于 pytest 发现，product_completion 表示核心产品闭环验证。
from fastapi.testclient import TestClient

from app.main import app


def headers(client: TestClient) -> dict[str, str]:
    response = client.post(
        "/api/auth/login",
        json={"email": "demo@aitestflow.local", "password": "demo"},
    )
    assert response.status_code == 200
    return {"Authorization": f"Bearer {response.json()['token']}"}


def test_product_operations_complete_core_workflows() -> None:
    client = TestClient(app)
    with client:
        auth = headers(client)

        created_task = client.post(
            "/api/automation/tasks",
            headers=auth,
            json={
                "name": "登录链路 UI 回归",
                "target": "python -m pytest local_tests -q",
                "status": "待执行",
                "pass_rate": 0,
                "duration": "-",
                "last_run": "未执行",
                "logs": "[READY] waiting for execution",
            },
        )
        assert created_task.status_code == 200
        task_id = created_task.json()["id"]

        run = client.post(f"/api/automation/tasks/{task_id}/run", headers=auth)
        assert run.status_code == 200
        assert run.json()["status"] == "执行完成"

        history = client.get("/api/automation/runs", headers=auth)
        assert history.status_code == 200
        assert any(item["task_id"] == task_id for item in history.json())

        export = client.get("/api/reports/1/export", headers=auth)
        assert export.status_code == 200
        assert "灵测AI" in export.text

        notifications = client.get("/api/notifications", headers=auth)
        assert notifications.status_code == 200
        assert len(notifications.json()) >= 1

        comment = client.post(
            "/api/comments/bug/1",
            headers=auth,
            json={"content": "已补充自动化回归用例，等待验证。"},
        )
        assert comment.status_code == 200
        assert comment.json()["entity_type"] == "bug"

        comments = client.get("/api/comments/bug/1", headers=auth)
        assert comments.status_code == 200
        assert any(item["content"] == "已补充自动化回归用例，等待验证。" for item in comments.json())

        integration = client.post(
            "/api/integrations/openai/test",
            headers=auth,
            json={"apiKeyConfigured": False, "model": "mock-gpt-4.1"},
        )
        assert integration.status_code == 200
        assert integration.json()["mode"] == "mock"
