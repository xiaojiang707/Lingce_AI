# 用途：定义产品运营、自动化任务和调度相关数据模型。
# 命名原因：product_ops 与产品运营模块同名，表示其请求响应模型。
from pydantic import BaseModel


class AutomationTaskCreate(BaseModel):
    name: str
    target: str
    status: str
    pass_rate: int
    duration: str
    last_run: str
    logs: str


class AutomationScheduleCreate(BaseModel):
    task_id: int
    name: str
    mode: str = "daily"
    interval_minutes: int = 1440
    weekday: int | None = None
    run_time: str = "09:00"
    enabled: bool = True
    retry_limit: int = 1
    retry_delay_minutes: int = 5


class AutomationScheduleUpdate(BaseModel):
    task_id: int | None = None
    name: str | None = None
    mode: str | None = None
    interval_minutes: int | None = None
    weekday: int | None = None
    run_time: str | None = None
    enabled: bool | None = None
    retry_limit: int | None = None
    retry_delay_minutes: int | None = None


class CommentCreate(BaseModel):
    content: str


class IntegrationTestRequest(BaseModel):
    apiKeyConfigured: bool = False
    model: str = "mock-gpt-4.1"


class ReportGenerateRequest(BaseModel):
    title: str | None = None
    scope_type: str = "all"
    scope_id: int | None = None
    format: str = "markdown"
