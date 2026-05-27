# 用途：提供登录、注册、用户信息、密码修改和认证审计接口。
# 命名原因：auth 是 authentication 的常用缩写，表示认证模块。
from fastapi import APIRouter, Depends, HTTPException, Request

from app.schemas.auth import AuthAuditLog, AuthResponse, ChangePasswordRequest, LoginRequest, RegisterRequest, User, WeChatMockLoginRequest
from app.services.auth_service import (
    change_password,
    create_access_token,
    enrich_user,
    list_auth_audit_logs,
    login_user,
    mock_wechat_login,
    record_auth_audit,
    register_user,
    require_demo_token,
    wechat_config,
)


router = APIRouter()


@router.post("/login", response_model=AuthResponse)
def login(payload: LoginRequest, request: Request) -> AuthResponse:
    try:
        user = login_user(payload.email, payload.password)
    except HTTPException as exc:
        record_auth_audit(payload.email, "login", False, request, detail=exc.detail)
        raise
    record_auth_audit(payload.email, "login", True, request, user_id=user["id"], detail="password login")
    user = enrich_user(user)
    return AuthResponse(token=create_access_token(user), user=User(**user))


@router.post("/register", response_model=AuthResponse)
def register(payload: RegisterRequest, request: Request) -> AuthResponse:
    try:
        user = register_user(payload.email, payload.password, payload.name)
    except HTTPException as exc:
        record_auth_audit(payload.email, "register", False, request, detail=exc.detail)
        raise
    record_auth_audit(payload.email, "register", True, request, user_id=user["id"], detail="password register")
    user = enrich_user(user)
    return AuthResponse(token=create_access_token(user), user=User(**user))


@router.get("/me", response_model=User)
def me(user: dict = Depends(require_demo_token)) -> User:
    return User(**user)


@router.post("/change-password", response_model=User)
def change_my_password(payload: ChangePasswordRequest, request: Request, user: dict = Depends(require_demo_token)) -> User:
    try:
        updated = change_password(user, payload.old_password, payload.new_password)
    except HTTPException as exc:
        record_auth_audit(user["email"], "change_password", False, request, user_id=user["id"], detail=exc.detail)
        raise
    record_auth_audit(user["email"], "change_password", True, request, user_id=user["id"], detail="password changed")
    return User(**updated)


@router.get("/audit-logs", response_model=list[AuthAuditLog])
def audit_logs(user: dict = Depends(require_demo_token)) -> list[AuthAuditLog]:
    return [AuthAuditLog(**item) for item in list_auth_audit_logs(user)]


@router.get("/wechat/config")
def get_wechat_config() -> dict:
    return wechat_config()


@router.post("/wechat/mock-login", response_model=AuthResponse)
def wechat_mock_login(payload: WeChatMockLoginRequest, request: Request) -> AuthResponse:
    user = mock_wechat_login(payload.code, payload.nickname)
    record_auth_audit(user["email"], "wechat_mock_login", True, request, user_id=user["id"], detail="wechat mock login")
    user = enrich_user(user)
    return AuthResponse(token=create_access_token(user), user=User(**user))
