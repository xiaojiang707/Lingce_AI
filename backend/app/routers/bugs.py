# 用途：提供 Bug 管理相关接口。
# 命名原因：bugs 使用复数，表示 Bug 资源集合接口。
from fastapi import APIRouter, Depends

from app.database.session import dict_from_row, dicts_from_rows, get_connection
from app.schemas.common import DeleteResponse
from app.schemas.entities import Bug, BugBase, TestCase, TransitionRequest
from app.services.auth_service import require_demo_token
from app.services.crud import create_item, delete_item, get_item, list_items, update_item
from app.services.file_service import list_entity_attachments


router = APIRouter(dependencies=[Depends(require_demo_token)])


@router.get("", response_model=list[Bug])
def list_bugs() -> list[Bug]:
    return [Bug(**item) for item in list_items("bugs")]


@router.post("", response_model=Bug)
def create_bug(payload: BugBase) -> Bug:
    return Bug(**create_item("bugs", payload.model_dump()))


@router.get("/{item_id}/detail")
def bug_detail(item_id: int) -> dict:
    bug = get_item("bugs", item_id)
    with get_connection() as conn:
        requirement = dict_from_row(conn.execute("SELECT * FROM requirements WHERE id = ?", (bug.get("requirement_id"),)).fetchone())
        test_case = dict_from_row(conn.execute("SELECT * FROM test_cases WHERE id = ?", (bug.get("test_case_id"),)).fetchone())
        regression_runs = dicts_from_rows(conn.execute("SELECT * FROM bug_regression_runs WHERE bug_id = ? ORDER BY id DESC", (item_id,)).fetchall())
        comments = dicts_from_rows(
            conn.execute(
                "SELECT * FROM comments WHERE entity_type = 'bug' AND entity_id = ? ORDER BY id DESC",
                (item_id,),
            ).fetchall()
        )
    attachments = list_entity_attachments("bug", item_id)
    return {
        "bug": bug,
        "requirement": requirement,
        "testCase": test_case,
        "regressionRuns": regression_runs,
        "comments": comments,
        "attachments": attachments,
        "stats": {
            "runCount": len(regression_runs),
            "lastStatus": regression_runs[0]["status"] if regression_runs else "未执行",
            "passCount": len([run for run in regression_runs if run["status"] in ("passed", "通过")]),
            "reopenCount": bug.get("reopen_count") or 0,
            "attachmentCount": len(attachments),
        },
    }


@router.put("/{item_id}", response_model=Bug)
def update_bug(item_id: int, payload: BugBase) -> Bug:
    return Bug(**update_item("bugs", item_id, payload.model_dump()))


@router.delete("/{item_id}", response_model=DeleteResponse)
def delete_bug(item_id: int) -> DeleteResponse:
    return DeleteResponse(**delete_item("bugs", item_id))


@router.post("/{item_id}/transition", response_model=Bug)
def transition_bug(item_id: int, payload: TransitionRequest) -> Bug:
    bug = get_item("bugs", item_id)
    reopen_delta = 1 if payload.status == "重新打开" and bug.get("status") != "重新打开" else 0
    with get_connection() as conn:
        conn.execute(
            "UPDATE bugs SET status = ?, reopen_count = COALESCE(reopen_count, 0) + ? WHERE id = ?",
            (payload.status, reopen_delta, item_id),
        )
        conn.commit()
    return Bug(**get_item("bugs", item_id))


@router.post("/{item_id}/generate-regression-case", response_model=TestCase)
def generate_regression_case(item_id: int) -> TestCase:
    return TestCase(**_ensure_regression_case(item_id))


@router.post("/{item_id}/run-regression")
def run_regression(item_id: int, user: dict = Depends(require_demo_token)) -> dict:
    bug = get_item("bugs", item_id)
    test_case = _ensure_regression_case(item_id)
    failed = bug["severity"] == "Critical" and bug["status"] in ("新建", "修复中")
    status = "failed" if failed else "passed"
    pass_rate = 0 if failed else 100
    next_bug_status = "重新打开" if failed else "已解决"
    next_case_status = "失败" if failed else "通过"
    ai_summary = "回归失败，建议重新打开缺陷并补充日志与接口层验证。" if failed else "回归通过，缺陷可进入关闭或发布评审流程。"
    log = (
        f"[REGRESSION] Bug #{item_id} {bug['title']}\n"
        f"[CASE] {test_case['title']}\n"
        "[PASS] 准备测试数据\n"
        f"[{'FAIL' if failed else 'PASS'}] 执行回归验证\n"
        f"[DONE] {status}"
    )
    with get_connection() as conn:
        cursor = conn.execute(
            """
            INSERT INTO bug_regression_runs
                (bug_id, test_case_id, status, pass_rate, executor, log, ai_summary)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (item_id, test_case["id"], status, pass_rate, user["name"], log, ai_summary),
        )
        conn.execute("UPDATE test_cases SET status = ? WHERE id = ?", (next_case_status, test_case["id"]))
        conn.execute(
            "UPDATE bugs SET status = ?, reopen_count = COALESCE(reopen_count, 0) + ? WHERE id = ?",
            (next_bug_status, 1 if failed else 0, item_id),
        )
        conn.execute(
            "INSERT INTO notifications (title, content, tone, read) VALUES (?, ?, ?, 0)",
            ("Bug 回归验证完成", f"{bug['title']} 回归结果：{status}，通过率 {pass_rate}%。", "red" if failed else "green"),
        )
        conn.commit()
        run = dict_from_row(conn.execute("SELECT * FROM bug_regression_runs WHERE id = ?", (cursor.lastrowid,)).fetchone())
    return {"run": run, "bug": get_item("bugs", item_id), "testCase": get_item("test_cases", test_case["id"])}


def _ensure_regression_case(bug_id: int) -> dict:
    bug = get_item("bugs", bug_id)
    if bug.get("test_case_id"):
        with get_connection() as conn:
            existing = dict_from_row(conn.execute("SELECT * FROM test_cases WHERE id = ?", (bug["test_case_id"],)).fetchone())
            if existing:
                return existing

    with get_connection() as conn:
        cursor = conn.execute(
            """
            INSERT INTO test_cases
                (title, precondition, steps, expected_result, priority, status, requirement_id, case_type, review_status, module_id, iteration_id)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                f"{bug['title']} - 回归验证",
                "缺陷已完成修复并部署到目标测试环境。",
                "准备缺陷复现数据\n执行原始复现步骤\n验证修复结果\n检查相关日志与回归影响",
                "原缺陷不再复现，关联链路保持稳定，并产生可追踪验证记录。",
                "P0" if bug["severity"] == "Critical" else "P1",
                "待执行",
                bug.get("requirement_id"),
                "回归",
                "已通过",
                None,
                bug.get("iteration_id"),
            ),
        )
        case_id = cursor.lastrowid
        conn.execute("UPDATE bugs SET test_case_id = ? WHERE id = ?", (case_id, bug_id))
        conn.commit()
        return dict_from_row(conn.execute("SELECT * FROM test_cases WHERE id = ?", (case_id,)).fetchone())
