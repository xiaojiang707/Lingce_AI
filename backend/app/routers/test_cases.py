# 用途：提供测试用例管理和评审接口。
# 命名原因：test_cases 表示测试用例资源，使用下划线符合 Python 文件命名。
from fastapi import APIRouter, Depends

from app.schemas.common import DeleteResponse
from app.schemas.entities import TestCase, TestCaseBase, TestCaseReviewRequest
from app.services.auth_service import require_demo_token
from app.services.crud import create_item, delete_item, get_item, list_items, update_item
from app.database.session import dict_from_row, dicts_from_rows, get_connection
from app.services.file_service import list_entity_attachments


router = APIRouter(dependencies=[Depends(require_demo_token)])


@router.get("", response_model=list[TestCase])
def list_test_cases() -> list[TestCase]:
    return [TestCase(**item) for item in list_items("test_cases")]


@router.post("", response_model=TestCase)
def create_test_case(payload: TestCaseBase) -> TestCase:
    return TestCase(**create_item("test_cases", payload.model_dump()))


@router.get("/{item_id}/detail")
def get_test_case_detail(item_id: int) -> dict:
    test_case = get_item("test_cases", item_id)
    with get_connection() as conn:
        requirement = dict_from_row(conn.execute("SELECT * FROM requirements WHERE id = ?", (test_case.get("requirement_id"),)).fetchone())
        bugs = dicts_from_rows(conn.execute("SELECT * FROM bugs WHERE test_case_id = ? ORDER BY id DESC", (item_id,)).fetchall())
        regression_runs = dicts_from_rows(conn.execute("SELECT * FROM bug_regression_runs WHERE test_case_id = ? ORDER BY id DESC", (item_id,)).fetchall())
        comments = dicts_from_rows(
            conn.execute(
                "SELECT * FROM comments WHERE entity_type = 'test_case' AND entity_id = ? ORDER BY id DESC",
                (item_id,),
            ).fetchall()
        )
        execution_results = dicts_from_rows(
            conn.execute(
                """
                SELECT results.*, runs.status AS run_status, runs.created_at AS run_created_at
                FROM test_run_results results
                JOIN test_runs runs ON runs.id = results.run_id
                WHERE results.case_title = ?
                ORDER BY results.id DESC
                LIMIT 20
                """,
                (test_case["title"],),
            ).fetchall()
        )
    attachments = list_entity_attachments("test_case", item_id)
    return {
        "testCase": test_case,
        "requirement": requirement,
        "bugs": bugs,
        "regressionRuns": regression_runs,
        "executionResults": execution_results,
        "comments": comments,
        "attachments": attachments,
        "stats": {
            "bugCount": len(bugs),
            "regressionRunCount": len(regression_runs),
            "executionResultCount": len(execution_results),
            "attachmentCount": len(attachments),
        },
    }


@router.put("/{item_id}", response_model=TestCase)
def update_test_case(item_id: int, payload: TestCaseBase) -> TestCase:
    return TestCase(**update_item("test_cases", item_id, payload.model_dump()))


@router.delete("/{item_id}", response_model=DeleteResponse)
def delete_test_case(item_id: int) -> DeleteResponse:
    return DeleteResponse(**delete_item("test_cases", item_id))


@router.post("/{item_id}/review", response_model=TestCase)
def review_test_case(item_id: int, payload: TestCaseReviewRequest) -> TestCase:
    get_item("test_cases", item_id)
    with get_connection() as conn:
        conn.execute("UPDATE test_cases SET review_status = ? WHERE id = ?", (payload.review_status, item_id))
        conn.commit()
    return TestCase(**get_item("test_cases", item_id))
