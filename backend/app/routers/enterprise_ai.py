# 用途：提供企业 AI Provider、Prompt 模板、调用和审计接口。
# 命名原因：enterprise_ai 表示企业 AI 管理模块，使用下划线符合 Python 命名习惯。
from fastapi import APIRouter, Depends

from app.schemas.enterprise_ai import AIInvokeRequest, AIProviderCreate, PromptTemplateCreate
from app.services import enterprise_ai_service
from app.services.auth_service import require_demo_token


router = APIRouter(dependencies=[Depends(require_demo_token)])


@router.get("/providers")
def providers() -> list[dict]:
    return enterprise_ai_service.list_providers()


@router.post("/providers")
def create_provider(payload: AIProviderCreate, user: dict = Depends(require_demo_token)) -> dict:
    return enterprise_ai_service.create_provider(payload.model_dump(), user)


@router.post("/providers/{provider_id}/test")
def test_provider(provider_id: int, user: dict = Depends(require_demo_token)) -> dict:
    return enterprise_ai_service.test_provider(provider_id, user)


@router.get("/prompt-templates")
def templates() -> list[dict]:
    return enterprise_ai_service.list_templates()


@router.post("/prompt-templates")
def create_template(payload: PromptTemplateCreate, user: dict = Depends(require_demo_token)) -> dict:
    return enterprise_ai_service.create_template(payload.model_dump(), user)


@router.post("/invoke")
def invoke(payload: AIInvokeRequest, user: dict = Depends(require_demo_token)) -> dict:
    return enterprise_ai_service.invoke(payload.model_dump(), user)


@router.get("/invocations")
def invocations() -> list[dict]:
    return enterprise_ai_service.invocation_logs()


@router.get("/usage")
def usage() -> dict:
    return enterprise_ai_service.usage_summary()


@router.get("/audit")
def audit() -> list[dict]:
    return enterprise_ai_service.audit_logs()


@router.get("/fallback-policy")
def fallback_policy() -> dict:
    return enterprise_ai_service.fallback_policy()

