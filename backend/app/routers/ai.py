# 用途：提供 AI 分析、生成用例、聊天和报告类接口。
# 命名原因：ai 直接对应 AI 能力模块，文件名短且和接口前缀一致。
from fastapi import APIRouter, Depends

from app.schemas.ai import AIResponse, ChatRequest, TextPayload
from app.services import ai_service
from app.services.auth_service import require_demo_token


router = APIRouter(dependencies=[Depends(require_demo_token)])


@router.post("/analyze-requirement", response_model=AIResponse)
def analyze_requirement(payload: TextPayload) -> AIResponse:
    return ai_service.requirement_analysis(payload.text)


@router.post("/generate-cases", response_model=AIResponse)
def generate_cases(payload: TextPayload) -> AIResponse:
    return ai_service.generate_cases(payload.text)


@router.post("/analyze-bug", response_model=AIResponse)
def analyze_bug(payload: TextPayload) -> AIResponse:
    return ai_service.bug_analysis(payload.text)


@router.post("/daily-report", response_model=AIResponse)
def daily_report() -> AIResponse:
    return ai_service.daily_report()


@router.post("/chat", response_model=AIResponse)
def chat(payload: ChatRequest) -> AIResponse:
    return ai_service.chat_reply(payload.message)


@router.post("/requirement-quality", response_model=AIResponse)
def requirement_quality(payload: TextPayload) -> AIResponse:
    return ai_service.requirement_quality(payload.text)


@router.post("/release-risk", response_model=AIResponse)
def release_risk(payload: TextPayload) -> AIResponse:
    return ai_service.release_risk(payload.text)
