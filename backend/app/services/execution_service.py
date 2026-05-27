# 用途：实现测试执行中心环境、套件、计划运行和结果分析逻辑。
# 命名原因：execution_service 表示执行中心的业务服务。
from fastapi import HTTPException

from app.database.session import dict_from_row, dicts_from_rows, get_connection
from app.services.local_test_runner import run_pytest_command, validate_suite_command


SUPPORTED_RUNNER_TYPES = {"pytest", "selenium", "appium", "npm"}
SUPPORTED_FRAMEWORKS = {"pytest", "selenium", "appium", "npm"}


def create_environment(payload: dict) -> dict:
    runner_type = payload["runner_type"].strip().lower()
    if runner_type not in SUPPORTED_RUNNER_TYPES:
        raise HTTPException(status_code=400, detail=f"Unsupported runner type: {payload['runner_type']}")
    payload = {**payload, "runner_type": runner_type}
    with get_connection() as conn:
        cursor = conn.execute(
            """
            INSERT INTO execution_environments
                (name, runner_type, base_url, capabilities, status)
            VALUES (?, ?, ?, ?, ?)
            """,
            (payload["name"], payload["runner_type"], payload["base_url"], payload["capabilities"], payload["status"]),
        )
        conn.commit()
        return get_environment(cursor.lastrowid)


def list_environments() -> list[dict]:
    with get_connection() as conn:
        rows = conn.execute("SELECT * FROM execution_environments ORDER BY id DESC").fetchall()
        return dicts_from_rows(rows)


def get_environment(environment_id: int) -> dict:
    with get_connection() as conn:
        row = conn.execute("SELECT * FROM execution_environments WHERE id = ?", (environment_id,)).fetchone()
        item = dict_from_row(row)
        if not item:
            raise HTTPException(status_code=404, detail="Environment not found")
        return item


def create_suite(payload: dict) -> dict:
    framework = payload["framework"].strip().lower()
    if framework not in SUPPORTED_FRAMEWORKS:
        raise HTTPException(status_code=400, detail=f"Unsupported test framework: {payload['framework']}")
    validate_suite_command(framework, payload["command"])
    payload = {**payload, "framework": framework}
    with get_connection() as conn:
        cursor = conn.execute(
            """
            INSERT INTO test_suites
                (name, framework, suite_type, command, case_count)
            VALUES (?, ?, ?, ?, ?)
            """,
            (payload["name"], payload["framework"], payload["suite_type"], payload["command"], payload["case_count"]),
        )
        conn.commit()
        return get_suite(cursor.lastrowid)


def list_suites() -> list[dict]:
    with get_connection() as conn:
        rows = conn.execute("SELECT * FROM test_suites ORDER BY id DESC").fetchall()
        return dicts_from_rows(rows)


def get_suite(suite_id: int) -> dict:
    with get_connection() as conn:
        row = conn.execute("SELECT * FROM test_suites WHERE id = ?", (suite_id,)).fetchone()
        item = dict_from_row(row)
        if not item:
            raise HTTPException(status_code=404, detail="Suite not found")
        return item


def create_plan(payload: dict) -> dict:
    get_environment(payload["environment_id"])
    get_suite(payload["suite_id"])
    with get_connection() as conn:
        cursor = conn.execute(
            """
            INSERT INTO test_plans
                (name, environment_id, suite_id, schedule, owner, status)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (payload["name"], payload["environment_id"], payload["suite_id"], payload["schedule"], payload["owner"], "ready"),
        )
        conn.commit()
        return get_plan(cursor.lastrowid)


def list_plans() -> list[dict]:
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT plans.*, envs.name AS environment_name, suites.name AS suite_name, suites.framework
            FROM test_plans plans
            JOIN execution_environments envs ON envs.id = plans.environment_id
            JOIN test_suites suites ON suites.id = plans.suite_id
            ORDER BY plans.id DESC
            """
        ).fetchall()
        return dicts_from_rows(rows)


def get_plan(plan_id: int) -> dict:
    with get_connection() as conn:
        row = conn.execute("SELECT * FROM test_plans WHERE id = ?", (plan_id,)).fetchone()
        item = dict_from_row(row)
        if not item:
            raise HTTPException(status_code=404, detail="Plan not found")
        return item


def run_plan(plan_id: int) -> dict:
    plan = get_plan(plan_id)
    suite = get_suite(plan["suite_id"])
    validate_suite_command(suite["framework"], suite["command"])
    run_result = run_pytest_command(suite["command"], fallback_to_sample=True)
    status = run_result["status"]
    with get_connection() as conn:
        cursor = conn.execute(
            """
            INSERT INTO test_runs
                (plan_id, status, pass_rate, total_cases, passed_cases, failed_cases, duration, log)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                plan_id,
                status,
                run_result["pass_rate"],
                run_result["total_cases"],
                run_result["passed_cases"],
                run_result["failed_cases"],
                run_result["duration"],
                run_result["log"],
            ),
        )
        run_id = cursor.lastrowid
        for result in run_result["results"]:
            conn.execute(
                """
                INSERT INTO test_run_results
                    (run_id, case_title, status, duration, error_message)
                VALUES (?, ?, ?, ?, ?)
                """,
                (run_id, result["case_title"], result["status"], result["duration"], result["error_message"]),
            )
        conn.execute("UPDATE test_plans SET status = ? WHERE id = ?", (status, plan_id))
        conn.execute(
            "INSERT INTO notifications (title, content, tone, read) VALUES (?, ?, ?, 0)",
            ("测试计划执行完成", f"{plan['name']} 执行结果：{status}，通过率 {run_result['pass_rate']}%。", "green" if status == "passed" else "red"),
        )
        conn.commit()
        return get_run(run_id)


def list_runs() -> list[dict]:
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT runs.*, plans.name AS plan_name
            FROM test_runs runs
            JOIN test_plans plans ON plans.id = runs.plan_id
            ORDER BY runs.id DESC
            """
        ).fetchall()
        return dicts_from_rows(rows)


def get_run(run_id: int) -> dict:
    with get_connection() as conn:
        row = conn.execute("SELECT * FROM test_runs WHERE id = ?", (run_id,)).fetchone()
        run = dict_from_row(row)
        if not run:
            raise HTTPException(status_code=404, detail="Run not found")
        results = dicts_from_rows(conn.execute("SELECT * FROM test_run_results WHERE run_id = ? ORDER BY id", (run_id,)).fetchall())
        run["results"] = results
        return run


def analyze_run(run_id: int) -> dict:
    run = get_run(run_id)
    failed = run["failed_cases"] > 0
    return {
        "run_id": run_id,
        "summary": "本次真实执行存在失败用例，建议先查看日志中的失败断言、环境路径和测试数据，再决定是否提交 Bug 或回归修复。" if failed else "本次真实执行全部通过，可以作为本机冒烟结果沉淀到报告和发布准入判断中。",
        "risk_level": "高" if failed else "低",
        "suggestions": [
            "把失败用例关联到对应需求或 Bug，便于后续回归闭环。",
            "检查 pytest 命令、工作目录、依赖包和测试数据是否与本机环境一致。",
            "稳定后可以把这条计划作为每日本机冒烟任务。",
        ] if failed else [
            "保留本次运行结果，作为本机真实自动化接入的基线。",
            "下一步可以把真实接口测试、UI 测试或回归测试逐步加入同一个 pytest 套件。",
        ],
    }
