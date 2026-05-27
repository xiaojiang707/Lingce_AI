# 用途：实现用户认证、密码处理、Token 校验和审计记录逻辑。
# 命名原因：auth_service 表示认证模块的业务服务。
import base64
import hashlib
import hmac
import json
import os
import secrets
import time
from typing import Any

from fastapi import Header, HTTPException, Request

from app.database.session import dict_from_row, dicts_from_rows, get_connection


DEMO_TOKEN = "demo-token-ai-testflow"
JWT_SECRET = os.getenv("AITESTFLOW_JWT_SECRET", "dev-change-me-before-production")
JWT_ISSUER = "ai-testflow"
TOKEN_TTL_SECONDS = 60 * 60 * 8
MIN_PASSWORD_LENGTH = 8


def _b64url_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _b64url_decode(data: str) -> bytes:
    padding = "=" * (-len(data) % 4)
    return base64.urlsafe_b64decode((data + padding).encode("ascii"))


def hash_password(password: str, salt: str | None = None) -> str:
    salt = salt or secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 120_000)
    return f"pbkdf2_sha256${salt}${digest.hex()}"


def verify_password(password: str, password_hash: str | None) -> bool:
    if not password_hash:
        return False
    try:
        algorithm, salt, expected = password_hash.split("$", 2)
    except ValueError:
        return False
    if algorithm != "pbkdf2_sha256":
        return False
    actual = hash_password(password, salt).split("$", 2)[2]
    return hmac.compare_digest(actual, expected)


def create_access_token(user: dict[str, Any]) -> str:
    now = int(time.time())
    header = {"alg": "HS256", "typ": "JWT"}
    payload = {
        "sub": str(user["id"]),
        "email": user["email"],
        "name": user["name"],
        "role": user["role"],
        "iss": JWT_ISSUER,
        "iat": now,
        "exp": now + TOKEN_TTL_SECONDS,
    }
    signing_input = f"{_b64url_encode(json.dumps(header, separators=(',', ':')).encode())}.{_b64url_encode(json.dumps(payload, separators=(',', ':')).encode())}"
    signature = hmac.new(JWT_SECRET.encode("utf-8"), signing_input.encode("ascii"), hashlib.sha256).digest()
    return f"{signing_input}.{_b64url_encode(signature)}"


def enrich_user(user: dict[str, Any]) -> dict[str, Any]:
    role_key, permissions = user_permissions(user["id"])
    enriched = dict(user)
    enriched["organization_role"] = role_key
    enriched["permissions"] = permissions
    return enriched


def decode_access_token(token: str) -> dict[str, Any]:
    try:
        header_part, payload_part, signature_part = token.split(".")
    except ValueError as exc:
        raise HTTPException(status_code=401, detail="Invalid token") from exc
    signing_input = f"{header_part}.{payload_part}"
    expected = _b64url_encode(hmac.new(JWT_SECRET.encode("utf-8"), signing_input.encode("ascii"), hashlib.sha256).digest())
    if not hmac.compare_digest(signature_part, expected):
        raise HTTPException(status_code=401, detail="Invalid token signature")
    payload = json.loads(_b64url_decode(payload_part))
    if payload.get("iss") != JWT_ISSUER or int(payload.get("exp", 0)) < int(time.time()):
        raise HTTPException(status_code=401, detail="Token expired or invalid")
    return payload


def get_user_by_email(email: str) -> dict | None:
    with get_connection() as conn:
        return dict_from_row(conn.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone())


def get_user_by_id(user_id: int) -> dict | None:
    with get_connection() as conn:
        return dict_from_row(conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone())


def register_user(email: str, password: str, name: str, auth_provider: str = "password") -> dict:
    if auth_provider == "password":
        _validate_password_strength(password)
    existing = get_user_by_email(email)
    if existing:
        if auth_provider == "password" and not existing.get("password_hash"):
            with get_connection() as conn:
                conn.execute(
                    "UPDATE users SET name = ?, password_hash = ?, auth_provider = 'password', is_active = 1 WHERE id = ?",
                    (name, hash_password(password), existing["id"]),
                )
                conn.commit()
            return get_user_by_id(existing["id"])
        if auth_provider == "password" and existing.get("password_hash") and not verify_password(password, existing["password_hash"]):
            raise HTTPException(status_code=409, detail="Email already registered")
        return existing
    with get_connection() as conn:
        cursor = conn.execute(
            "INSERT INTO users (name, email, role, password_hash, auth_provider, is_active) VALUES (?, ?, ?, ?, ?, 1)",
            (name, email, "AI Test Engineer", hash_password(password) if password else None, auth_provider),
        )
        conn.commit()
        row = conn.execute("SELECT * FROM users WHERE id = ?", (cursor.lastrowid,)).fetchone()
        user = dict_from_row(row)
    _ensure_default_membership(user)
    return user


def login_user(email: str, password: str) -> dict:
    user = get_user_by_email(email)
    if not user:
        raise HTTPException(status_code=401, detail="Invalid email or password")
    if not user.get("is_active"):
        raise HTTPException(status_code=403, detail="User is disabled")
    if not user.get("password_hash"):
        # Backfill the local demo user on first real-password login.
        with get_connection() as conn:
            conn.execute("UPDATE users SET password_hash = ?, auth_provider = 'password', last_login_at = CURRENT_TIMESTAMP WHERE id = ?", (hash_password(password), user["id"]))
            conn.commit()
        return get_user_by_id(user["id"])
    if not verify_password(password, user["password_hash"]):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    with get_connection() as conn:
        conn.execute("UPDATE users SET last_login_at = CURRENT_TIMESTAMP WHERE id = ?", (user["id"],))
        conn.commit()
    user = get_user_by_id(user["id"])
    _ensure_default_membership(user)
    return user


def login_or_create_user(email: str, name: str | None = None) -> dict:
    existing = get_user_by_email(email)
    if existing:
        _ensure_default_membership(existing)
        return existing
    return register_user(email=email, password="demo123456", name=name or email.split("@")[0])


def require_demo_token(authorization: str | None = Header(default=None)) -> dict:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing bearer token")
    token = authorization.replace("Bearer ", "")
    if token == DEMO_TOKEN:
        return enrich_user(login_or_create_user("demo@aitestflow.local", "Alex Chen"))
    payload = decode_access_token(token)
    user = get_user_by_id(int(payload["sub"]))
    if not user:
        raise HTTPException(status_code=401, detail="User not found")
    return enrich_user(user)


def change_password(user: dict, old_password: str, new_password: str) -> dict:
    current = get_user_by_id(user["id"])
    if not current or not verify_password(old_password, current.get("password_hash")):
        raise HTTPException(status_code=400, detail="Old password is incorrect")
    _validate_password_strength(new_password)
    with get_connection() as conn:
        conn.execute("UPDATE users SET password_hash = ?, auth_provider = 'password' WHERE id = ?", (hash_password(new_password), user["id"]))
        conn.commit()
    return enrich_user(get_user_by_id(user["id"]))


def record_auth_audit(email: str, event: str, success: bool, request: Request | None = None, user_id: int | None = None, detail: str = "") -> None:
    ip_address = request.client.host if request and request.client else "local"
    user_agent = request.headers.get("user-agent", "") if request else ""
    with get_connection() as conn:
        conn.execute(
            """
            INSERT INTO auth_audit_logs (user_id, email, event, success, ip_address, user_agent, detail)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (user_id, email, event, 1 if success else 0, ip_address, user_agent[:255], detail[:500]),
        )
        conn.commit()


def list_auth_audit_logs(user: dict, limit: int = 80) -> list[dict]:
    role_key, _ = user_permissions(user["id"])
    with get_connection() as conn:
        if role_key == "owner":
            rows = conn.execute("SELECT * FROM auth_audit_logs ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
        else:
            rows = conn.execute("SELECT * FROM auth_audit_logs WHERE user_id = ? OR email = ? ORDER BY id DESC LIMIT ?", (user["id"], user["email"], limit)).fetchall()
    return dicts_from_rows(rows)


def user_permissions(user_id: int) -> tuple[str, list[str]]:
    with get_connection() as conn:
        member = dict_from_row(conn.execute("SELECT * FROM organization_members WHERE user_id = ? AND status = 'active' ORDER BY id LIMIT 1", (user_id,)).fetchone())
        if not member:
            return "viewer", ["project:read", "report:read"]
        role = dict_from_row(conn.execute("SELECT * FROM roles WHERE key = ?", (member["role_key"],)).fetchone())
    permissions = role["permissions"].split(",") if role and role.get("permissions") else ["project:read", "report:read"]
    return member["role_key"], permissions


def has_permission(user: dict, permission: str) -> bool:
    _, permissions = user_permissions(user["id"])
    return permission in permissions or "org:admin" in permissions


def require_permission(permission: str):
    from fastapi import Depends

    def dependency(user: dict = Depends(require_demo_token)) -> dict:
        if not has_permission(user, permission):
            raise HTTPException(status_code=403, detail=f"Missing permission: {permission}")
        return user

    return dependency


def wechat_config() -> dict:
    app_id = os.getenv("WECHAT_APP_ID", "")
    redirect_uri = os.getenv("WECHAT_REDIRECT_URI", "http://localhost:8000/api/auth/wechat/callback")
    return {
        "enabled": bool(app_id),
        "appId": app_id,
        "redirectUri": redirect_uri,
        "mode": "live" if app_id else "mock",
        "authorizeUrl": "https://open.weixin.qq.com/connect/qrconnect" if app_id else "",
    }


def mock_wechat_login(code: str, nickname: str) -> dict:
    email = f"wechat-{hashlib.sha1(code.encode('utf-8')).hexdigest()[:10]}@wechat.local"
    return register_user(email=email, password="", name=nickname or "WeChat User", auth_provider="wechat")


def _validate_password_strength(password: str) -> None:
    if not password or len(password) < MIN_PASSWORD_LENGTH:
        raise HTTPException(status_code=400, detail=f"Password must be at least {MIN_PASSWORD_LENGTH} characters")


def _ensure_default_membership(user: dict | None) -> None:
    if not user:
        return
    with get_connection() as conn:
        if conn.execute("SELECT COUNT(*) AS count FROM organizations").fetchone()["count"] == 0:
            conn.execute("INSERT INTO organizations (name, domain, plan) VALUES (?, ?, ?)", ("灵测AI Local", "local", "Personal"))
        org_id = conn.execute("SELECT id FROM organizations ORDER BY id LIMIT 1").fetchone()["id"]
        if conn.execute("SELECT COUNT(*) AS count FROM teams").fetchone()["count"] == 0:
            conn.execute("INSERT INTO teams (organization_id, name, description) VALUES (?, ?, ?)", (org_id, "个人测试工作台", "本机个人使用的默认团队。"))
        team_id = conn.execute("SELECT id FROM teams ORDER BY id LIMIT 1").fetchone()["id"]
        if conn.execute("SELECT COUNT(*) AS count FROM roles").fetchone()["count"] == 0:
            default_roles = [
                ("owner", "Owner", "拥有本机平台全部权限", "org:admin,member:write,project:read,project:write,test:write,bug:write,automation:run,report:read,report:export,integration:admin"),
                ("qa_lead", "测试负责人", "管理测试计划、用例、Bug 和报告", "project:read,project:write,test:write,bug:write,automation:run,report:read,report:export"),
                ("tester", "测试工程师", "维护需求、用例、Bug 和执行记录", "project:read,test:write,bug:write,automation:run,report:read"),
                ("developer", "开发负责人", "查看项目并处理 Bug", "project:read,bug:write,ci:read,log:analyze,report:read"),
                ("viewer", "只读访客", "只读查看项目和报告", "project:read,report:read"),
            ]
            conn.executemany("INSERT INTO roles (key, name, description, permissions) VALUES (?, ?, ?, ?)", default_roles)
        member_count = conn.execute("SELECT COUNT(*) AS count FROM organization_members").fetchone()["count"]
        user_member = conn.execute("SELECT COUNT(*) AS count FROM organization_members WHERE user_id = ?", (user["id"],)).fetchone()["count"]
        if user_member == 0:
            role_key = "owner" if member_count == 0 or user["email"] == "demo@aitestflow.local" or "Admin" in user.get("name", "") else "tester"
            conn.execute(
                "INSERT INTO organization_members (organization_id, user_id, team_id, role_key, status) VALUES (?, ?, ?, ?, ?)",
                (org_id, user["id"], team_id, role_key, "active"),
            )
        conn.commit()
