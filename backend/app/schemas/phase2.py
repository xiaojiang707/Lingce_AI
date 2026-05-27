# 用途：定义第二阶段扩展能力相关数据模型。
# 命名原因：phase2 沿用第二阶段能力命名，表示该页面的数据模型。
from pydantic import BaseModel


class ProfileUpdate(BaseModel):
    name: str
    role: str
    bio: str
    timezone: str
    theme: str


class MockUploadRequest(BaseModel):
    name: str
    category: str


class FileLinkRequest(BaseModel):
    entity_type: str
    entity_id: int | None = None
