# 用途：提供仪表盘首页所需的汇总数据接口。
# 命名原因：dashboard 对应首页仪表盘模块，和前端页面命名一致。
from fastapi import APIRouter, Depends

from app.database.session import dict_from_row, dicts_from_rows, get_connection
from app.services import workflow_service
from app.services.auth_service import require_demo_token


router = APIRouter(dependencies=[Depends(require_demo_token)])


@router.get("/summary")
def summary() -> dict:
    with get_connection() as conn:
        project_count = conn.execute("SELECT COUNT(*) AS count FROM projects").fetchone()["count"]
        case_count = conn.execute("SELECT COUNT(*) AS count FROM test_cases").fetchone()["count"]
        bug_count = conn.execute("SELECT COUNT(*) AS count FROM bugs").fetchone()["count"]
        open_bug_count = conn.execute("SELECT COUNT(*) AS count FROM bugs WHERE status NOT IN ('已关闭', '已解决')").fetchone()["count"]
        tasks = dicts_from_rows(conn.execute("SELECT * FROM automation_tasks ORDER BY id LIMIT 4").fetchall())
        iteration = dict_from_row(conn.execute("SELECT * FROM iterations ORDER BY id LIMIT 1").fetchone()) or {}
        release = workflow_service.release_quality(conn, iteration.get("id"))

    return {
        "metrics": [
            {"label": "项目数量", "value": project_count, "trend": "+18%", "tone": "blue"},
            {"label": "用例数量", "value": case_count, "trend": "+32%", "tone": "emerald"},
            {"label": "Bug 数量", "value": bug_count, "trend": f"{open_bug_count} open", "tone": "rose"},
            {"label": "测试通过率", "value": "94%", "trend": "+6.2%", "tone": "violet"},
        ],
        "qualityTrend": [82, 86, 84, 91, 89, 94, 96],
        "todayTasks": tasks,
        "currentIteration": iteration,
        "iterationQuality": release,
        "aiInsights": [
            "当前迭代发布风险集中在引用来源为空和低置信度兜底策略，建议先补齐回归用例。",
            "高风险需求已经关联用例和缺陷，追踪矩阵可用于发布评审前的覆盖率检查。",
            "核心 API 冒烟集稳定，可以纳入每日自动化执行，并将失败日志推送到协作频道。",
        ],
    }
