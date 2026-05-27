# 用途：定义项目、需求、用例、Bug 等基础业务实体模型。
# 命名原因：entities 表示基础业务实体集合，如项目、需求、Bug。
from pydantic import BaseModel


class ProductBase(BaseModel):
    name: str
    version: str
    owner: str
    status: str
    description: str


class Product(ProductBase):
    id: int
    created_at: str


class IterationBase(BaseModel):
    product_id: int
    name: str
    version: str
    owner: str
    start_date: str
    end_date: str
    status: str
    goal: str


class Iteration(IterationBase):
    id: int
    created_at: str


class ModuleBase(BaseModel):
    product_id: int
    name: str
    owner: str
    status: str
    description: str


class Module(ModuleBase):
    id: int
    created_at: str


class ProjectBase(BaseModel):
    name: str
    description: str
    status: str


class Project(ProjectBase):
    id: int
    created_at: str


class RequirementBase(BaseModel):
    title: str
    priority: str
    module: str
    description: str
    status: str = "待评审"
    iteration_id: int | None = None
    module_id: int | None = None
    owner: str = "Alex Chen"
    acceptance_criteria: str = "完成主流程、异常流、权限和可观测性验收。"
    risk_score: int = 68


class Requirement(RequirementBase):
    id: int
    created_at: str


class TestCaseBase(BaseModel):
    title: str
    precondition: str
    steps: str
    expected_result: str
    priority: str
    status: str = "待执行"
    requirement_id: int | None = None
    case_type: str = "功能"
    review_status: str = "待评审"
    module_id: int | None = None
    iteration_id: int | None = None


class TestCase(TestCaseBase):
    id: int
    created_at: str


class BugBase(BaseModel):
    title: str
    description: str
    severity: str
    status: str
    assignee: str
    requirement_id: int | None = None
    test_case_id: int | None = None
    iteration_id: int | None = None
    environment: str = "staging"
    reopen_count: int = 0
    fix_version: str = "Sprint 12"


class Bug(BugBase):
    id: int
    created_at: str


class TransitionRequest(BaseModel):
    status: str


class TestCaseReviewRequest(BaseModel):
    review_status: str
