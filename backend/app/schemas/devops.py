# 用途：定义 DevOps 仓库和流水线相关数据模型。
# 命名原因：devops 与 DevOps 模块同名，表示流水线和仓库模型。
from pydantic import BaseModel


class RepositoryCreate(BaseModel):
    provider: str
    name: str
    repo_url: str
    default_branch: str
    token: str = ""


class PipelineCreate(BaseModel):
    repository_id: int
    name: str
    provider: str
    trigger_type: str
    config_ref: str

