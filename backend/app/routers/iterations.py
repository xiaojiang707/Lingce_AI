# 用途：提供产品迭代管理接口。
# 命名原因：iterations 使用复数，表示迭代资源集合接口。
from fastapi import APIRouter, Depends

from app.schemas.common import DeleteResponse
from app.schemas.entities import Iteration, IterationBase
from app.services.auth_service import require_demo_token
from app.services.crud import create_item, delete_item, list_items, update_item


router = APIRouter(dependencies=[Depends(require_demo_token)])


@router.get("", response_model=list[Iteration])
def list_iterations() -> list[Iteration]:
    return [Iteration(**item) for item in list_items("iterations")]


@router.post("", response_model=Iteration)
def create_iteration(payload: IterationBase) -> Iteration:
    return Iteration(**create_item("iterations", payload.model_dump()))


@router.put("/{item_id}", response_model=Iteration)
def update_iteration(item_id: int, payload: IterationBase) -> Iteration:
    return Iteration(**update_item("iterations", item_id, payload.model_dump()))


@router.delete("/{item_id}", response_model=DeleteResponse)
def delete_iteration(item_id: int) -> DeleteResponse:
    return DeleteResponse(**delete_item("iterations", item_id))
