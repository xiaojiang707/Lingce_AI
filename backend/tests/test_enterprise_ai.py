# 用途：验证企业 AI Provider、Prompt、调用和审计流程。
# 命名原因：test_ 前缀便于 pytest 发现，enterprise_ai 对应企业 AI 模块。
from uuid import uuid4

from fastapi.testclient import TestClient

from app.main import app


def auth_headers(client: TestClient) -> dict[str, str]:
    email = f"ai-admin-{uuid4().hex[:8]}@example.com"
    response = client.post(
        "/api/auth/register",
        json={"name": "AI Admin", "email": email, "password": "StrongPass123"},
    )
    assert response.status_code == 200
    return {"Authorization": f"Bearer {response.json()['token']}"}


def test_enterprise_ai_provider_template_invocation_and_audit_flow() -> None:
    client = TestClient(app)
    with client:
        headers = auth_headers(client)

        provider = client.post(
            "/api/enterprise-ai/providers",
            headers=headers,
            json={
                "name": "OpenAI 生产配置",
                "provider_type": "openai",
                "base_url": "https://api.openai.com/v1",
                "model": "gpt-4.1",
                "api_key": "mock-key",
                "fallback_provider": "mock-local",
                "status": "enabled",
            },
        )
        assert provider.status_code == 200, provider.text
        provider_id = provider.json()["id"]

        test_call = client.post(f"/api/enterprise-ai/providers/{provider_id}/test", headers=headers)
        assert test_call.status_code == 200
        assert test_call.json()["mode"] in ["mock", "live"]

        template = client.post(
            "/api/enterprise-ai/prompt-templates",
            headers=headers,
            json={
                "name": "失败日志分析模板",
                "scenario": "log_analysis",
                "system_prompt": "你是企业级测试专家。",
                "user_prompt": "请分析以下失败日志：{{log}}",
                "version": "1.0.0",
            },
        )
        assert template.status_code == 200, template.text

        invocation = client.post(
            "/api/enterprise-ai/invoke",
            headers=headers,
            json={
                "provider_id": provider_id,
                "template_id": template.json()["id"],
                "input_text": "AssertionError: duplicate callback changed status twice",
                "scenario": "log_analysis",
            },
        )
        assert invocation.status_code == 200
        assert invocation.json()["status"] == "success"
        assert invocation.json()["usage"]["total_tokens"] > 0

        logs = client.get("/api/enterprise-ai/invocations", headers=headers)
        assert logs.status_code == 200
        assert any(item["provider_id"] == provider_id for item in logs.json())

        usage = client.get("/api/enterprise-ai/usage", headers=headers)
        assert usage.status_code == 200
        assert usage.json()["total_calls"] >= 1

        audit = client.get("/api/enterprise-ai/audit", headers=headers)
        assert audit.status_code == 200
        assert len(audit.json()) >= 1
