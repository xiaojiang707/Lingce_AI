# 用途：验证企业认证、登录和审计能力。
# 命名原因：test_ 前缀便于 pytest 发现，enterprise_auth 对应企业认证能力。
from fastapi.testclient import TestClient
from uuid import uuid4

from app.main import app


def test_password_login_uses_real_password_and_jwt_token() -> None:
    client = TestClient(app)
    with client:
        email = f"enterprise-{uuid4().hex[:8]}@example.com"
        registered = client.post(
            "/api/auth/register",
            json={"name": "Enterprise User", "email": email, "password": "StrongPass123"},
        )
        assert registered.status_code == 200, registered.text
        token = registered.json()["token"]
        assert token.count(".") == 2
        assert token != "demo-token-ai-testflow"

        wrong = client.post(
            "/api/auth/login",
            json={"email": email, "password": "wrong-password"},
        )
        assert wrong.status_code == 401

        correct = client.post(
            "/api/auth/login",
            json={"email": email, "password": "StrongPass123"},
        )
        assert correct.status_code == 200

        me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {correct.json()['token']}"})
        assert me.status_code == 200
        assert me.json()["email"] == email


def test_wechat_auth_is_configurable_and_has_mock_dev_login() -> None:
    client = TestClient(app)
    with client:
        config = client.get("/api/auth/wechat/config")
        assert config.status_code == 200
        assert "enabled" in config.json()

        login = client.post("/api/auth/wechat/mock-login", json={"code": "mock-code", "nickname": "微信测试用户"})
        assert login.status_code == 200
        assert login.json()["user"]["email"].endswith("@wechat.local")
