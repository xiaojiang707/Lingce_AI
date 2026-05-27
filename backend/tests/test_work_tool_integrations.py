# 用途：验证外部工作工具连接、同步和导入流程。
# 命名原因：test_ 前缀便于 pytest 发现，work_tool_integrations 表示工作工具集成流程。
from uuid import uuid4

from fastapi.testclient import TestClient

from app.main import app


def auth_headers(client: TestClient) -> dict[str, str]:
    email = f"tool-admin-{uuid4().hex[:8]}@example.com"
    response = client.post(
        "/api/auth/register",
        json={"name": "Tool Admin", "email": email, "password": "StrongPass123"},
    )
    assert response.status_code == 200
    return {"Authorization": f"Bearer {response.json()['token']}"}


def test_work_tool_connection_sync_and_import() -> None:
    client = TestClient(app)
    with client:
        headers = auth_headers(client)

        created = client.post(
            "/api/work-tools/connections",
            headers=headers,
            json={
                "provider": "jira",
                "name": "公司 Jira",
                "base_url": "https://jira.example.com",
                "project_key": "QA",
                "auth_type": "api_token",
                "token": "mock-token",
            },
        )
        assert created.status_code == 200, created.text
        connection = created.json()
        assert connection["provider"] == "jira"

        test = client.post(f"/api/work-tools/connections/{connection['id']}/test", headers=headers)
        assert test.status_code == 200
        assert test.json()["status"] in ["mock connected", "connected"]

        sync = client.post(f"/api/work-tools/connections/{connection['id']}/sync", headers=headers)
        assert sync.status_code == 200
        assert sync.json()["importable_count"] >= 2

        items = client.get(f"/api/work-tools/connections/{connection['id']}/items", headers=headers)
        assert items.status_code == 200
        assert len(items.json()) >= 2

        imported_requirement = client.post(
            f"/api/work-tools/items/{items.json()[0]['id']}/import",
            headers=headers,
        )
        assert imported_requirement.status_code == 200
        assert imported_requirement.json()["target_type"] in ["requirement", "bug"]

        history = client.get("/api/work-tools/sync-history", headers=headers)
        assert history.status_code == 200
        assert len(history.json()) >= 1
