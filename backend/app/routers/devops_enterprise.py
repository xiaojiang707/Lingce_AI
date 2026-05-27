# 用途：提供代码仓库、流水线、构建记录和日志分析接口。
# 命名原因：devops 表示研发运维流水线能力，enterprise 表示企业级扩展模块。
from fastapi import APIRouter, Depends

from app.schemas.devops import PipelineCreate, RepositoryCreate
from app.services import devops_service
from app.services.auth_service import require_demo_token


router = APIRouter(dependencies=[Depends(require_demo_token)])


@router.get("/repositories")
def repositories() -> list[dict]:
    return devops_service.list_repositories()


@router.post("/repositories")
def create_repository(payload: RepositoryCreate) -> dict:
    return devops_service.create_repository(payload.model_dump())


@router.post("/repositories/{repository_id}/test")
def test_repository(repository_id: int) -> dict:
    return devops_service.test_repository(repository_id)


@router.get("/pipelines")
def pipelines() -> list[dict]:
    return devops_service.list_pipelines()


@router.post("/pipelines")
def create_pipeline(payload: PipelineCreate) -> dict:
    return devops_service.create_pipeline(payload.model_dump())


@router.post("/pipelines/{pipeline_id}/trigger")
def trigger_pipeline(pipeline_id: int) -> dict:
    return devops_service.trigger_pipeline(pipeline_id)


@router.get("/builds")
def builds() -> list[dict]:
    return devops_service.list_builds()


@router.post("/builds/{build_id}/analyze-log")
def analyze_build_log(build_id: int) -> dict:
    return devops_service.analyze_build_log(build_id)

