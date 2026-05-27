# 用途：定义协作通知、频道、审批和消息数据模型。
# 命名原因：collab 与协作模块同名，表示协作相关数据模型。
from pydantic import BaseModel


class ChannelCreate(BaseModel):
    provider: str
    name: str
    webhook_url: str
    secret: str = ""
    status: str = "enabled"


class AlertRuleCreate(BaseModel):
    name: str
    event_type: str
    channel_id: int
    severity: str
    enabled: bool = True


class DailyReportSend(BaseModel):
    channel_id: int
    title: str
    content: str


class ApprovalCreate(BaseModel):
    title: str
    description: str
    approver: str
    status: str = "pending"


class ApprovalDecision(BaseModel):
    decision: str

