# 用途：验证 DevOps 仓库、流水线、构建和日志分析流程。
# 命名原因：test_ 前缀便于 pytest 发现，devops_integrations 表示 DevOps 集成流程。
from uuid import uuid4

from fastapi.testclient import TestClient

from app.main import app


def auth_headers(client: TestClient) -> dict[str, str]:
    email = f"devops-admin-{uuid4().hex[:8]}@example.com"
    response = client.post(
        "/api/auth/register",
        json={"name": "DevOps Admin", "email": email, "password": "StrongPass123"},
    )
    assert response.status_code == 200
    return {"Authorization": f"Bearer {response.json()['token']}"}


def test_repository_pipeline_build_and_log_analysis_flow() -> None:
    client = TestClient(app)
    with client:
        headers = auth_headers(client)

        repo = client.post(
            "/api/devops/repositories",
            headers=headers,
            json={
                "provider": "gitlab",
                "name": "payment-service",
                "repo_url": "https://gitlab.example.com/qa/payment-service",
                "default_branch": "main",
                "token": "mock-token",
            },
        )
        assert repo.status_code == 200, repo.text
        repo_id = repo.json()["id"]

        test = client.post(f"/api/devops/repositories/{repo_id}/test", headers=headers)
        assert test.status_code == 200
        assert test.json()["status"] in ["mock connected", "connected"]

        pipeline = client.post(
            "/api/devops/pipelines",
            headers=headers,
            json={
                "repository_id": repo_id,
                "name": "Nightly Regression",
                "provider": "github-actions",
                "trigger_type": "manual",
                "config_ref": "nightly-regression",
            },
        )
        assert pipeline.status_code == 200, pipeline.text
        pipeline_id = pipeline.json()["id"]

        build = client.post(f"/api/devops/pipelines/{pipeline_id}/trigger", headers=headers)
        assert build.status_code == 200
        assert build.json()["pipeline_id"] == pipeline_id
        assert build.json()["status"] in ["success", "failed", "running"]

        builds = client.get("/api/devops/builds", headers=headers)
        assert builds.status_code == 200
        assert any(item["pipeline_id"] == pipeline_id for item in builds.json())

        analysis = client.post(f"/api/devops/builds/{build.json()['id']}/analyze-log", headers=headers)
        assert analysis.status_code == 200
        assert "summary" in analysis.json()
        assert len(analysis.json()["suggestions"]) >= 1
