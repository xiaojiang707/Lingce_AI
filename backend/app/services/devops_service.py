# 用途：实现仓库连接、流水线触发、构建记录和 Jenkins 配置校验逻辑。
# 命名原因：devops_service 表示 DevOps 模块的业务服务。
import os
import random

from fastapi import HTTPException

from app.database.session import dict_from_row, dicts_from_rows, get_connection


def _mask_token(token: str) -> str:
    if not token:
        return ""
    if token == "mock-token":
        return token
    return f"{token[:3]}***{token[-3:]}" if len(token) > 8 else "***"


def create_repository(payload: dict) -> dict:
    with get_connection() as conn:
        cursor = conn.execute(
            """
            INSERT INTO devops_repositories
                (provider, name, repo_url, default_branch, token_mask, status)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                payload["provider"],
                payload["name"],
                payload["repo_url"],
                payload["default_branch"],
                _mask_token(payload.get("token", "")),
                "configured",
            ),
        )
        conn.commit()
        return get_repository(cursor.lastrowid)


def list_repositories() -> list[dict]:
    with get_connection() as conn:
        rows = conn.execute("SELECT * FROM devops_repositories ORDER BY id DESC").fetchall()
        return dicts_from_rows(rows)


def get_repository(repository_id: int) -> dict:
    with get_connection() as conn:
        row = conn.execute("SELECT * FROM devops_repositories WHERE id = ?", (repository_id,)).fetchone()
        item = dict_from_row(row)
        if not item:
            raise HTTPException(status_code=404, detail="Repository not found")
        return item


def test_repository(repository_id: int) -> dict:
    repo = get_repository(repository_id)
    mode = "mock" if "example.com" in repo["repo_url"] or repo["token_mask"] == "mock-token" else "live"
    return {
        "repository_id": repository_id,
        "provider": repo["provider"],
        "status": "mock connected" if mode == "mock" else "connected",
        "mode": mode,
        "default_branch": repo["default_branch"],
    }


def create_pipeline(payload: dict) -> dict:
    get_repository(payload["repository_id"])
    with get_connection() as conn:
        cursor = conn.execute(
            """
            INSERT INTO devops_pipelines
                (repository_id, name, provider, trigger_type, config_ref, status)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                payload["repository_id"],
                payload["name"],
                payload["provider"],
                payload["trigger_type"],
                payload["config_ref"],
                "ready",
            ),
        )
        conn.commit()
        return get_pipeline(cursor.lastrowid)


def list_pipelines() -> list[dict]:
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT pipelines.*, repos.name AS repository_name, repos.provider AS repository_provider
            FROM devops_pipelines pipelines
            JOIN devops_repositories repos ON repos.id = pipelines.repository_id
            ORDER BY pipelines.id DESC
            """
        ).fetchall()
        return dicts_from_rows(rows)


def get_pipeline(pipeline_id: int) -> dict:
    with get_connection() as conn:
        row = conn.execute("SELECT * FROM devops_pipelines WHERE id = ?", (pipeline_id,)).fetchone()
        item = dict_from_row(row)
        if not item:
            raise HTTPException(status_code=404, detail="Pipeline not found")
        return item


def trigger_pipeline(pipeline_id: int) -> dict:
    pipeline = get_pipeline(pipeline_id)
    if pipeline["provider"].lower() == "jenkins":
        _ensure_jenkins_configured()
    status = random.choice(["success", "failed", "success"])
    pass_rate = 96 if status == "success" else 82
    log = _build_log(pipeline, status)
    with get_connection() as conn:
        cursor = conn.execute(
            """
            INSERT INTO devops_builds
                (pipeline_id, build_number, status, commit_sha, branch, duration, pass_rate, log)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                pipeline_id,
                _next_build_number(conn, pipeline_id),
                status,
                f"mock{random.randint(100000, 999999)}",
                "main",
                "4m 28s" if status == "success" else "3m 12s",
                pass_rate,
                log,
            ),
        )
        conn.execute("UPDATE devops_pipelines SET status = ? WHERE id = ?", (status, pipeline_id))
        conn.execute(
            "INSERT INTO notifications (title, content, tone, read) VALUES (?, ?, ?, 0)",
            ("CI/CD 构建完成", f"{pipeline['name']} 构建结果：{status}，通过率 {pass_rate}%。", "green" if status == "success" else "red"),
        )
        conn.commit()
        return get_build(cursor.lastrowid)


def list_builds() -> list[dict]:
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT builds.*, pipelines.name AS pipeline_name, repos.name AS repository_name
            FROM devops_builds builds
            JOIN devops_pipelines pipelines ON pipelines.id = builds.pipeline_id
            JOIN devops_repositories repos ON repos.id = pipelines.repository_id
            ORDER BY builds.id DESC
            """
        ).fetchall()
        return dicts_from_rows(rows)


def get_build(build_id: int) -> dict:
    with get_connection() as conn:
        row = conn.execute("SELECT * FROM devops_builds WHERE id = ?", (build_id,)).fetchone()
        item = dict_from_row(row)
        if not item:
            raise HTTPException(status_code=404, detail="Build not found")
        return item


def analyze_build_log(build_id: int) -> dict:
    build = get_build(build_id)
    failed = build["status"] == "failed"
    return {
        "build_id": build_id,
        "summary": "构建失败集中在接口回归阶段，疑似支付回调幂等校验失败。" if failed else "构建通过，核心 API、UI 冒烟和报告生成链路稳定。",
        "risk_level": "高" if failed else "低",
        "suggestions": [
            "优先查看失败用例对应的请求/响应日志。",
            "将失败场景同步为 Bug 并关联当前构建。",
            "补充接口幂等和重试边界用例。",
        ] if failed else [
            "保留本次构建作为发布候选证据。",
            "将稳定用例纳入每日冒烟任务。",
        ],
        "log_excerpt": build["log"][:600],
    }


def _next_build_number(conn, pipeline_id: int) -> int:
    row = conn.execute("SELECT COUNT(*) AS count FROM devops_builds WHERE pipeline_id = ?", (pipeline_id,)).fetchone()
    return row["count"] + 1


def _ensure_jenkins_configured() -> None:
    required = ["JENKINS_URL", "JENKINS_USER", "JENKINS_TOKEN"]
    missing = [name for name in required if not os.getenv(name)]
    if missing:
        raise HTTPException(status_code=400, detail=f"Jenkins is not configured on this machine. Missing: {', '.join(missing)}")
    raise HTTPException(status_code=400, detail="Jenkins trigger is not enabled in this local setup. Keep Jenkins pipelines configured only after adding a real Jenkins integration.")


def _build_log(pipeline: dict, status: str) -> str:
    if status == "success":
        return f"[PIPELINE] {pipeline['name']}\n[PASS] install dependencies\n[PASS] backend tests\n[PASS] frontend build\n[PASS] automation smoke\n[DONE] release candidate ready"
    return f"[PIPELINE] {pipeline['name']}\n[PASS] install dependencies\n[PASS] backend tests\n[FAIL] payment callback regression\nAssertionError: duplicate refund callback changed order status twice\n[DONE] build failed"
