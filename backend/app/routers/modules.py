# 用途：提供产品模块管理接口。
# 命名原因：modules 使用复数，表示产品模块资源集合接口。
from fastapi import APIRouter, Depends

from app.schemas.common import DeleteResponse
from app.schemas.entities import Module, ModuleBase
from app.services.auth_service import require_demo_token
from app.services.crud import create_item, delete_item, list_items, update_item


router = APIRouter(dependencies=[Depends(require_demo_token)])


@router.get("", response_model=list[Module])
def list_modules() -> list[Module]:
    return [Module(**item) for item in list_items("modules")]


@router.post("", response_model=Module)
def create_module(payload: ModuleBase) -> Module:
    return Module(**create_item("modules", payload.model_dump()))


@router.put("/{item_id}", response_model=Module)
def update_module(item_id: int, payload: ModuleBase) -> Module:
    return Module(**update_item("modules", item_id, payload.model_dump()))


@router.delete("/{item_id}", response_model=DeleteResponse)
def delete_module(item_id: int) -> DeleteResponse:
    return DeleteResponse(**delete_item("modules", item_id))
