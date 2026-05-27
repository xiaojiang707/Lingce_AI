# 用途：定义测试执行中心的环境、套件和计划数据模型。
# 命名原因：execution 与执行中心模块同名，表示执行相关模型。
from pydantic import BaseModel


class ExecutionEnvironmentCreate(BaseModel):
    name: str
    runner_type: str
    base_url: str
    capabilities: str
    status: str = "online"


class TestSuiteCreate(BaseModel):
    name: str
    framework: str
    suite_type: str
    command: str
    case_count: int


class TestPlanCreate(BaseModel):
    name: str
    environment_id: int
    suite_id: int
    schedule: str
    owner: str

