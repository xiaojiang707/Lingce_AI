# 用途：定义外部工作工具连接、事项和同步相关数据模型。
# 命名原因：work_tools 与外部工具模块同名，表示工具连接模型。
from pydantic import BaseModel


class WorkToolConnectionCreate(BaseModel):
    provider: str
    name: str
    base_url: str
    project_key: str
    auth_type: str
    token: str = ""

