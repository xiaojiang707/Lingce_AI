# 用途：验证测试执行中心环境、套件、计划和运行记录流程。
# 命名原因：test_ 前缀便于 pytest 发现，execution_center 对应测试执行中心。
from uuid import uuid4

from fastapi.testclient import TestClient

from app.main import app


def auth_headers(client: TestClient) -> dict[str, str]:
    email = f"exec-admin-{uuid4().hex[:8]}@example.com"
    response = client.post(
        "/api/auth/register",
        json={"name": "Execution Admin", "email": email, "password": "StrongPass123"},
    )
    assert response.status_code == 200
    return {"Authorization": f"Bearer {response.json()['token']}"}


def test_test_execution_environment_suite_plan_and_run_flow() -> None:
    client = TestClient(app)
    with client:
        headers = auth_headers(client)

        environment = client.post(
            "/api/execution/environments",
            headers=headers,
            json={
                "name": "Windows UI 执行机",
                "runner_type": "selenium",
                "base_url": "http://staging.example.com",
                "capabilities": "chrome,windows,1920x1080",
                "status": "online",
            },
        )
        assert environment.status_code == 200, environment.text
        environment_id = environment.json()["id"]

        suite = client.post(
            "/api/execution/suites",
            headers=headers,
            json={
                "name": "登录与报告冒烟套件",
                "framework": "pytest",
                "suite_type": "ui",
                "command": "pytest tests/ui/test_smoke.py -q",
                "case_count": 18,
            },
        )
        assert suite.status_code == 200, suite.text
        suite_id = suite.json()["id"]

        plan = client.post(
            "/api/execution/plans",
            headers=headers,
            json={
                "name": "灰度前 UI 冒烟计划",
                "environment_id": environment_id,
                "suite_id": suite_id,
                "schedule": "manual",
                "owner": "QA Lead",
            },
        )
        assert plan.status_code == 200, plan.text
        plan_id = plan.json()["id"]

        run = client.post(f"/api/execution/plans/{plan_id}/run", headers=headers)
        assert run.status_code == 200
        assert run.json()["plan_id"] == plan_id
        assert run.json()["status"] in ["passed", "failed"]

        runs = client.get("/api/execution/runs", headers=headers)
        assert runs.status_code == 200
        assert any(item["plan_id"] == plan_id for item in runs.json())

        detail = client.get(f"/api/execution/runs/{run.json()['id']}", headers=headers)
        assert detail.status_code == 200
        assert len(detail.json()["results"]) >= 1

        analysis = client.post(f"/api/execution/runs/{run.json()['id']}/ai-analysis", headers=headers)
        assert analysis.status_code == 200
        assert "summary" in analysis.json()
