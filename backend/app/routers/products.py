# 用途：提供产品管理接口。
# 命名原因：products 使用复数，表示产品资源集合接口。
from fastapi import APIRouter, Depends

from app.schemas.common import DeleteResponse
from app.schemas.entities import Product, ProductBase
from app.services.auth_service import require_demo_token
from app.services.crud import create_item, delete_item, list_items, update_item


router = APIRouter(dependencies=[Depends(require_demo_token)])


@router.get("", response_model=list[Product])
def list_products() -> list[Product]:
    return [Product(**item) for item in list_items("products")]


@router.post("", response_model=Product)
def create_product(payload: ProductBase) -> Product:
    return Product(**create_item("products", payload.model_dump()))


@router.put("/{item_id}", response_model=Product)
def update_product(item_id: int, payload: ProductBase) -> Product:
    return Product(**update_item("products", item_id, payload.model_dump()))


@router.delete("/{item_id}", response_model=DeleteResponse)
def delete_product(item_id: int) -> DeleteResponse:
    return DeleteResponse(**delete_item("products", item_id))
