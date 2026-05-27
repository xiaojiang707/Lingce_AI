# 用途：提供协作通知、频道、审批和消息接口。
# 命名原因：collab 是 collaboration 的常用缩写，表示协作能力。
from fastapi import APIRouter, Depends

from app.schemas.collab import AlertRuleCreate, ApprovalCreate, ApprovalDecision, ChannelCreate, DailyReportSend
from app.services import collab_service
from app.services.auth_service import require_demo_token


router = APIRouter(dependencies=[Depends(require_demo_token)])


@router.get("/providers")
def providers() -> list[dict]:
    return collab_service.providers()


@router.get("/channels")
def channels() -> list[dict]:
    return collab_service.list_channels()


@router.post("/channels")
def create_channel(payload: ChannelCreate) -> dict:
    return collab_service.create_channel(payload.model_dump())


@router.post("/channels/{channel_id}/test")
def test_channel(channel_id: int, user: dict = Depends(require_demo_token)) -> dict:
    return collab_service.test_channel(channel_id, user)


@router.get("/alert-rules")
def alert_rules() -> list[dict]:
    return collab_service.list_alert_rules()


@router.post("/alert-rules")
def create_alert_rule(payload: AlertRuleCreate) -> dict:
    return collab_service.create_alert_rule(payload.model_dump())


@router.post("/daily-reports/send")
def send_daily_report(payload: DailyReportSend, user: dict = Depends(require_demo_token)) -> dict:
    return collab_service.send_daily_report(payload.model_dump(), user)


@router.get("/approvals")
def approvals() -> list[dict]:
    return collab_service.list_approvals()


@router.post("/approvals")
def create_approval(payload: ApprovalCreate, user: dict = Depends(require_demo_token)) -> dict:
    return collab_service.create_approval(payload.model_dump(), user)


@router.put("/approvals/{approval_id}/decision")
def decide_approval(approval_id: int, payload: ApprovalDecision, user: dict = Depends(require_demo_token)) -> dict:
    return collab_service.decide_approval(approval_id, payload.decision, user)


@router.get("/messages")
def messages() -> list[dict]:
    return collab_service.list_messages()

