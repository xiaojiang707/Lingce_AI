# 用途：定义企业 AI Provider、Prompt 和调用相关数据模型。
# 命名原因：enterprise_ai 与企业 AI 模块同名，保持模块边界清晰。
from pydantic import BaseModel


class AIProviderCreate(BaseModel):
    name: str
    provider_type: str
    base_url: str
    model: str
    api_key: str = ""
    fallback_provider: str = "mock-local"
    status: str = "enabled"


class PromptTemplateCreate(BaseModel):
    name: str
    scenario: str
    system_prompt: str
    user_prompt: str
    version: str


class AIInvokeRequest(BaseModel):
    provider_id: int
    template_id: int
    input_text: str
    scenario: str

