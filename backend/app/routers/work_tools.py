# 用途：提供 Jira、禅道、TAPD 等外部工作工具连接和同步接口。
# 命名原因：work_tools 表示外部工作工具连接，使用下划线表达复合概念。
from fastapi import APIRouter, Depends

from app.schemas.work_tools import WorkToolConnectionCreate
from app.services import work_tool_service
from app.services.auth_service import require_demo_token


router = APIRouter(dependencies=[Depends(require_demo_token)])


@router.get("/providers")
def providers() -> list[dict]:
    return work_tool_service.list_providers()


@router.get("/connections")
def connections() -> list[dict]:
    return work_tool_service.list_connections()


@router.post("/connections")
def create_connection(payload: WorkToolConnectionCreate) -> dict:
    return work_tool_service.create_connection(payload.model_dump())


@router.post("/connections/{connection_id}/test")
def test_connection(connection_id: int) -> dict:
    return work_tool_service.test_connection(connection_id)


@router.post("/connections/{connection_id}/sync")
def sync_connection(connection_id: int) -> dict:
    return work_tool_service.sync_connection(connection_id)


@router.get("/connections/{connection_id}/items")
def items(connection_id: int) -> list[dict]:
    return work_tool_service.list_items(connection_id)


@router.post("/items/{item_id}/import")
def import_item(item_id: int) -> dict:
    return work_tool_service.import_item(item_id)


@router.get("/sync-history")
def sync_history() -> list[dict]:
    return work_tool_service.sync_history()

