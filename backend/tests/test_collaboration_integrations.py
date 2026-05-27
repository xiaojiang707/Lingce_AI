# 用途：验证协作通知、频道、审批和消息的集成流程。
# 命名原因：test_ 前缀便于 pytest 发现，integrations 表示跨接口集成流程。
from uuid import uuid4

from fastapi.testclient import TestClient

from app.main import app


def auth_headers(client: TestClient) -> dict[str, str]:
    email = f"collab-admin-{uuid4().hex[:8]}@example.com"
    response = client.post(
        "/api/auth/register",
        json={"name": "Collab Admin", "email": email, "password": "StrongPass123"},
    )
    assert response.status_code == 200
    return {"Authorization": f"Bearer {response.json()['token']}"}


def test_enterprise_notification_channel_rule_push_and_approval_flow() -> None:
    client = TestClient(app)
    with client:
        headers = auth_headers(client)

        channel = client.post(
            "/api/collab/channels",
            headers=headers,
            json={
                "provider": "feishu",
                "name": "测试团队飞书群",
                "webhook_url": "https://open.feishu.cn/mock-webhook",
                "secret": "mock-secret",
                "status": "enabled",
            },
        )
        assert channel.status_code == 200, channel.text
        channel_id = channel.json()["id"]

        test_send = client.post(f"/api/collab/channels/{channel_id}/test", headers=headers)
        assert test_send.status_code == 200
        assert test_send.json()["status"] in ["mock sent", "sent"]

        rule = client.post(
            "/api/collab/alert-rules",
            headers=headers,
            json={
                "name": "自动化失败告警",
                "event_type": "automation_failed",
                "channel_id": channel_id,
                "severity": "high",
                "enabled": True,
            },
        )
        assert rule.status_code == 200, rule.text

        daily = client.post(
            "/api/collab/daily-reports/send",
            headers=headers,
            json={"channel_id": channel_id, "title": "今日测试日报", "content": "通过率 94%，新增 Bug 3 个。"},
        )
        assert daily.status_code == 200
        assert daily.json()["status"] in ["mock sent", "sent"]

        approval = client.post(
            "/api/collab/approvals",
            headers=headers,
            json={
                "title": "灰度发布审批",
                "description": "支付链路回归通过后申请灰度。",
                "approver": "QA Lead",
                "status": "pending",
            },
        )
        assert approval.status_code == 200
        assert approval.json()["status"] == "pending"

        decided = client.put(f"/api/collab/approvals/{approval.json()['id']}/decision", headers=headers, json={"decision": "approved"})
        assert decided.status_code == 200
        assert decided.json()["status"] == "approved"

        messages = client.get("/api/collab/messages", headers=headers)
        assert messages.status_code == 200
        assert len(messages.json()) >= 2
