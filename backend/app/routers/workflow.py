# 用途：提供工作流看板、追踪矩阵和发布门禁接口。
# 命名原因：workflow 表示需求、用例、Bug 和发布门禁的流程能力。
from fastapi import APIRouter, Depends

from app.services import workflow_service
from app.services.auth_service import require_demo_token


router = APIRouter(dependencies=[Depends(require_demo_token)])


@router.get("/board")
def get_board() -> dict:
    return workflow_service.board()


@router.get("/traceability")
def get_traceability() -> dict:
    return workflow_service.traceability()


@router.get("/release-gate")
def get_release_gate() -> dict:
    return workflow_service.release_gate()


@router.post("/release-gate/report")
def create_release_report(user: dict = Depends(require_demo_token)) -> dict:
    return workflow_service.create_release_report(user)


@router.post("/release-gate/approval")
def create_release_approval(user: dict = Depends(require_demo_token)) -> dict:
    return workflow_service.create_release_approval(user)


@router.post("/release-gate/notify")
def send_release_notification(user: dict = Depends(require_demo_token)) -> dict:
    return workflow_service.send_release_notification(user)
