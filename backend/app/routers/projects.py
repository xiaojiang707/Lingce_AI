# 用途：提供项目管理接口。
# 命名原因：projects 使用复数，表示项目资源集合接口。
from fastapi import APIRouter, Depends

from app.schemas.common import DeleteResponse
from app.schemas.entities import Project, ProjectBase
from app.services.auth_service import require_demo_token
from app.services.crud import create_item, delete_item, list_items, update_item


router = APIRouter(dependencies=[Depends(require_demo_token)])


@router.get("", response_model=list[Project])
def list_projects() -> list[Project]:
    return [Project(**item) for item in list_items("projects")]


@router.post("", response_model=Project)
def create_project(payload: ProjectBase) -> Project:
    return Project(**create_item("projects", payload.model_dump()))


@router.put("/{item_id}", response_model=Project)
def update_project(item_id: int, payload: ProjectBase) -> Project:
    return Project(**update_item("projects", item_id, payload.model_dump()))


@router.delete("/{item_id}", response_model=DeleteResponse)
def delete_project(item_id: int) -> DeleteResponse:
    return DeleteResponse(**delete_item("projects", item_id))

