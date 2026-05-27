# 用途：提供测试执行中心的环境、套件、计划和运行记录接口。
# 命名原因：execution 表示测试执行中心，强调执行环境、计划和运行记录。
from fastapi import APIRouter, Depends

from app.schemas.execution import ExecutionEnvironmentCreate, TestPlanCreate, TestSuiteCreate
from app.services import execution_service
from app.services.auth_service import require_demo_token


router = APIRouter(dependencies=[Depends(require_demo_token)])


@router.get("/environments")
def environments() -> list[dict]:
    return execution_service.list_environments()


@router.post("/environments")
def create_environment(payload: ExecutionEnvironmentCreate) -> dict:
    return execution_service.create_environment(payload.model_dump())


@router.get("/suites")
def suites() -> list[dict]:
    return execution_service.list_suites()


@router.post("/suites")
def create_suite(payload: TestSuiteCreate) -> dict:
    return execution_service.create_suite(payload.model_dump())


@router.get("/plans")
def plans() -> list[dict]:
    return execution_service.list_plans()


@router.post("/plans")
def create_plan(payload: TestPlanCreate) -> dict:
    return execution_service.create_plan(payload.model_dump())


@router.post("/plans/{plan_id}/run")
def run_plan(plan_id: int) -> dict:
    return execution_service.run_plan(plan_id)


@router.get("/runs")
def runs() -> list[dict]:
    return execution_service.list_runs()


@router.get("/runs/{run_id}")
def run_detail(run_id: int) -> dict:
    return execution_service.get_run(run_id)


@router.post("/runs/{run_id}/ai-analysis")
def run_analysis(run_id: int) -> dict:
    return execution_service.analyze_run(run_id)

