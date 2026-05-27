# 用途：定义 AI 模块请求和响应数据模型。
# 命名原因：ai 与 AI 路由同名，表示该模块的数据结构。
from pydantic import BaseModel


class TextPayload(BaseModel):
    text: str


class ChatMessage(BaseModel):
    role: str
    content: str


class ChatRequest(BaseModel):
    message: str
    history: list[ChatMessage] = []


class AIResponse(BaseModel):
    title: str
    summary: str
    suggestions: list[str]
    markdown: str
    provider: str = "mock-local"
    model: str = "mock"
    mode: str = "mock"
    fallback_reason: str = ""
