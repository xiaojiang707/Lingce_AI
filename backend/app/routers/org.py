# 用途：提供组织、成员、角色和权限接口。
# 命名原因：org 是 organization 的常用缩写，表示组织管理。
from fastapi import APIRouter, Depends

from app.schemas.org import InviteMemberRequest, MemberRoleUpdateRequest, MemberStatusUpdateRequest, ProjectMemberRequest
from app.services import org_service
from app.services.auth_service import require_demo_token, require_permission


router = APIRouter(dependencies=[Depends(require_demo_token)])


@router.get("/overview")
def get_overview() -> dict:
    return org_service.overview()


@router.post("/members/invite")
def invite_member(payload: InviteMemberRequest, user: dict = Depends(require_permission("member:write"))) -> dict:
    return org_service.invite_member(payload.model_dump())


@router.put("/members/{member_id}/role")
def update_member_role(member_id: int, payload: MemberRoleUpdateRequest, user: dict = Depends(require_permission("member:write"))) -> dict:
    return org_service.update_member_role(member_id, payload.role_key)


@router.put("/members/{member_id}/status")
def update_member_status(member_id: int, payload: MemberStatusUpdateRequest, user: dict = Depends(require_permission("member:write"))) -> dict:
    return org_service.update_member_status(member_id, payload.status)


@router.post("/project-members")
def assign_project_member(payload: ProjectMemberRequest) -> dict:
    return org_service.assign_project_member(payload.model_dump())


@router.get("/my-permissions")
def get_my_permissions(user: dict = Depends(require_demo_token)) -> dict:
    return org_service.my_permissions(user)
