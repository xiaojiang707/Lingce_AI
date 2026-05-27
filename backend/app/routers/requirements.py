# 用途：提供需求管理和需求关联操作接口。
# 命名原因：requirements 使用业务术语，表示需求资源集合接口。
from fastapi import APIRouter, Depends

from app.database.session import dict_from_row, dicts_from_rows, get_connection
from app.schemas.common import DeleteResponse
from app.schemas.entities import Bug, BugBase, Requirement, RequirementBase, TestCase, TransitionRequest
from app.services.auth_service import require_demo_token
from app.services.crud import create_item, delete_item, get_item, list_items, update_item
from app.services.file_service import list_entity_attachments


router = APIRouter(dependencies=[Depends(require_demo_token)])


@router.get("", response_model=list[Requirement])
def list_requirements() -> list[Requirement]:
    return [Requirement(**item) for item in list_items("requirements")]


@router.post("", response_model=Requirement)
def create_requirement(payload: RequirementBase) -> Requirement:
    return Requirement(**create_item("requirements", payload.model_dump()))


@router.get("/{item_id}/detail")
def requirement_detail(item_id: int) -> dict:
    requirement = get_item("requirements", item_id)
    with get_connection() as conn:
        cases = dicts_from_rows(conn.execute("SELECT * FROM test_cases WHERE requirement_id = ? ORDER BY id DESC", (item_id,)).fetchall())
        bugs = dicts_from_rows(conn.execute("SELECT * FROM bugs WHERE requirement_id = ? ORDER BY id DESC", (item_id,)).fetchall())
        comments = dicts_from_rows(
            conn.execute(
                "SELECT * FROM comments WHERE entity_type = 'requirement' AND entity_id = ? ORDER BY id DESC",
                (item_id,),
            ).fetchall()
        )
    attachments = list_entity_attachments("requirement", item_id)
    open_bugs = [bug for bug in bugs if bug.get("status") not in ("已关闭", "已解决")]
    approved_cases = [case for case in cases if case.get("review_status") == "已通过"]
    return {
        "requirement": requirement,
        "testCases": cases,
        "bugs": bugs,
        "comments": comments,
        "attachments": attachments,
        "stats": {
            "caseCount": len(cases),
            "approvedCaseCount": len(approved_cases),
            "bugCount": len(bugs),
            "openBugCount": len(open_bugs),
            "coverage": round((len(approved_cases) / len(cases)) * 100) if cases else 0,
            "attachmentCount": len(attachments),
        },
    }


@router.put("/{item_id}", response_model=Requirement)
def update_requirement(item_id: int, payload: RequirementBase) -> Requirement:
    return Requirement(**update_item("requirements", item_id, payload.model_dump()))


@router.delete("/{item_id}", response_model=DeleteResponse)
def delete_requirement(item_id: int) -> DeleteResponse:
    return DeleteResponse(**delete_item("requirements", item_id))


@router.post("/{item_id}/transition", response_model=Requirement)
def transition_requirement(item_id: int, payload: TransitionRequest) -> Requirement:
    get_item("requirements", item_id)
    with get_connection() as conn:
        conn.execute("UPDATE requirements SET status = ? WHERE id = ?", (payload.status, item_id))
        conn.commit()
    return Requirement(**get_item("requirements", item_id))


@router.post("/{item_id}/bugs", response_model=Bug)
def create_requirement_bug(item_id: int, payload: BugBase) -> Bug:
    requirement = get_item("requirements", item_id)
    bug_payload = payload.model_dump()
    bug_payload["requirement_id"] = item_id
    bug_payload["iteration_id"] = requirement.get("iteration_id")
    bug_payload["test_case_id"] = payload.test_case_id
    return Bug(**create_item("bugs", bug_payload))


@router.post("/{item_id}/generate-cases", response_model=list[TestCase])
def generate_requirement_cases(item_id: int) -> list[TestCase]:
    requirement = get_item("requirements", item_id)
    case_types = [
        ("功能", "验证主流程可以按验收标准完成。", "准备合法数据\n执行核心业务操作\n检查状态与审计记录", "业务状态更新正确，并产生可追踪记录"),
        ("边界", "验证空值、超长值、特殊字符和重复提交。", "输入边界数据\n连续提交请求\n观察错误提示", "系统给出清晰提示，不产生脏数据"),
        ("异常", "验证依赖失败、弱网和超时场景。", "模拟接口超时或服务异常\n重试关键操作", "展示兜底提示并保留失败日志"),
        ("接口", "验证接口鉴权、幂等和错误码。", "调用核心接口\n重复发送相同请求\n检查响应结果", "接口返回稳定，重复请求不会造成重复写入"),
        ("安全", "验证越权访问和数据隔离。", "切换不同角色账号\n访问目标需求关联数据", "未授权用户被拒绝，并记录审计日志"),
        ("兼容性", "验证桌面端、移动端和不同主题展示。", "分别在深色、浅色主题和窄屏访问流程", "文字可读，布局不重叠，关键操作可完成"),
    ]
    created: list[dict] = []
    with get_connection() as conn:
        existing = conn.execute("SELECT * FROM test_cases WHERE requirement_id = ? ORDER BY id", (item_id,)).fetchall()
        existing_types = {row["case_type"] for row in existing}
        for case_type, precondition, steps, expected in case_types:
            if case_type in existing_types:
                continue
            cursor = conn.execute(
                """
                INSERT INTO test_cases
                  (title, precondition, steps, expected_result, priority, status, requirement_id, case_type, review_status, module_id, iteration_id)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    f"{requirement['title']} - {case_type}场景",
                    precondition,
                    steps,
                    expected,
                    requirement["priority"],
                    "待执行",
                    item_id,
                    case_type,
                    "待评审",
                    requirement.get("module_id"),
                    requirement.get("iteration_id"),
                ),
            )
            created_row = conn.execute("SELECT * FROM test_cases WHERE id = ?", (cursor.lastrowid,)).fetchone()
            created.append(dict_from_row(created_row))
        conn.commit()
        if not created:
            created = [dict_from_row(row) for row in existing]
    return [TestCase(**item) for item in created if item]
