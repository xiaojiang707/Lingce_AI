# 用途：验证组织、成员、角色和权限管理流程。
# 命名原因：test_ 前缀便于 pytest 发现，enterprise_org 对应组织权限能力。
from uuid import uuid4

from fastapi.testclient import TestClient

from app.main import app


def auth_headers(client: TestClient) -> dict[str, str]:
    email = f"org-admin-{uuid4().hex[:8]}@example.com"
    response = client.post(
        "/api/auth/register",
        json={"name": "Org Admin", "email": email, "password": "StrongPass123"},
    )
    assert response.status_code == 200
    return {"Authorization": f"Bearer {response.json()['token']}"}


def test_enterprise_org_roles_members_and_project_assignment() -> None:
    client = TestClient(app)
    with client:
        headers = auth_headers(client)

        overview = client.get("/api/org/overview", headers=headers)
        assert overview.status_code == 200
        assert "organization" in overview.json()
        assert len(overview.json()["roles"]) >= 4

        invite = client.post(
            "/api/org/members/invite",
            headers=headers,
            json={
                "name": "QA Lead",
                "email": f"qa-lead-{uuid4().hex[:8]}@example.com",
                "role_key": "qa_lead",
                "team_id": 1,
            },
        )
        assert invite.status_code == 200, invite.text
        member = invite.json()
        assert member["role_key"] == "qa_lead"
        assert member["status"] == "invited"

        assigned = client.post(
            "/api/org/project-members",
            headers=headers,
            json={"project_id": 1, "user_id": member["user_id"], "project_role": "测试负责人"},
        )
        assert assigned.status_code == 200, assigned.text
        assert assigned.json()["project_role"] == "测试负责人"

        permissions = client.get("/api/org/my-permissions", headers=headers)
        assert permissions.status_code == 200
        assert "project:read" in permissions.json()["permissions"]
