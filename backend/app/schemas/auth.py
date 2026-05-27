# 用途：定义认证、用户和审计相关数据模型。
# 命名原因：auth 与认证路由同名，保持路由和模型一一对应。
from pydantic import BaseModel


class LoginRequest(BaseModel):
    email: str
    password: str


class RegisterRequest(BaseModel):
    name: str
    email: str
    password: str


class User(BaseModel):
    id: int
    name: str
    email: str
    role: str
    created_at: str
    auth_provider: str = "password"
    is_active: int = 1
    last_login_at: str | None = None
    organization_role: str = "viewer"
    permissions: list[str] = []


class AuthResponse(BaseModel):
    token: str
    user: User


class WeChatMockLoginRequest(BaseModel):
    code: str
    nickname: str = "WeChat User"


class ChangePasswordRequest(BaseModel):
    old_password: str
    new_password: str


class AuthAuditLog(BaseModel):
    id: int
    user_id: int | None = None
    email: str
    event: str
    success: int
    ip_address: str
    user_agent: str
    detail: str
    created_at: str
