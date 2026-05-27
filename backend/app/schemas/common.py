# 用途：定义多个模块共享的通用数据模型。
# 命名原因：common 表示多个模块共享的通用模型。
from pydantic import BaseModel


class MessageResponse(BaseModel):
    message: str


class DeleteResponse(BaseModel):
    deleted: bool
    id: int

