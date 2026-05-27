# 用途：定义组织、成员、角色和权限数据模型。
# 命名原因：org 是 organization 缩写，表示组织权限模型。
from pydantic import BaseModel


class InviteMemberRequest(BaseModel):
    name: str
    email: str
    role_key: str
    team_id: int


class ProjectMemberRequest(BaseModel):
    project_id: int
    user_id: int
    project_role: str


class MemberRoleUpdateRequest(BaseModel):
    role_key: str


class MemberStatusUpdateRequest(BaseModel):
    status: str
