# 用途：实现需求、用例、Bug、追踪矩阵和发布门禁工作流逻辑。
# 命名原因：workflow_service 表示工作流模块的业务服务。
from app.database.session import dict_from_row, dicts_from_rows, get_connection


DONE_REQUIREMENT_STATUSES = ("已完成", "已关闭", "已验证")
READY_CASE_REVIEW_STATUSES = ("已通过", "通过")
CLOSED_BUG_STATUSES = ("已关闭", "已解决", "已验证")


def _current_iteration(conn) -> dict:
    row = conn.execute("SELECT * FROM iterations ORDER BY id LIMIT 1").fetchone()
    return dict_from_row(row) or {}


def board() -> dict:
    with get_connection() as conn:
        iteration = _current_iteration(conn)
        iteration_id = iteration.get("id")
        requirements = dicts_from_rows(
            conn.execute(
                "SELECT * FROM requirements WHERE iteration_id = COALESCE(?, iteration_id) ORDER BY risk_score DESC, id DESC",
                (iteration_id,),
            ).fetchall()
        )
        test_cases = dicts_from_rows(
            conn.execute(
                "SELECT * FROM test_cases WHERE iteration_id = COALESCE(?, iteration_id) ORDER BY id DESC",
                (iteration_id,),
            ).fetchall()
        )
        bugs = dicts_from_rows(
            conn.execute(
                "SELECT * FROM bugs WHERE iteration_id = COALESCE(?, iteration_id) ORDER BY id DESC",
                (iteration_id,),
            ).fetchall()
        )
        release = release_quality(conn, iteration_id)
    return {"iteration": iteration, "lanes": {"requirements": requirements, "testCases": test_cases, "bugs": bugs}, "release": release}


def traceability() -> dict:
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT
              req.id AS requirement_id,
              req.title AS requirement_title,
              req.status AS requirement_status,
              req.priority AS priority,
              req.risk_score AS risk_score,
              COUNT(DISTINCT tc.id) AS case_count,
              COUNT(DISTINCT bug.id) AS bug_count,
              SUM(CASE WHEN bug.status NOT IN ('已关闭', '已解决', '已验证') THEN 1 ELSE 0 END) AS open_bug_count
            FROM requirements req
            LEFT JOIN test_cases tc ON tc.requirement_id = req.id
            LEFT JOIN bugs bug ON bug.requirement_id = req.id
            GROUP BY req.id
            ORDER BY req.risk_score DESC, req.id DESC
            """
        ).fetchall()
        matrix = dicts_from_rows(rows)
    return {"matrix": matrix}


def release_quality(conn, iteration_id: int | None) -> dict:
    req_total = conn.execute("SELECT COUNT(*) AS count FROM requirements WHERE iteration_id = COALESCE(?, iteration_id)", (iteration_id,)).fetchone()["count"]
    req_done = conn.execute(
        f"SELECT COUNT(*) AS count FROM requirements WHERE iteration_id = COALESCE(?, iteration_id) AND status IN ({_placeholders(DONE_REQUIREMENT_STATUSES)})",
        (iteration_id, *DONE_REQUIREMENT_STATUSES),
    ).fetchone()["count"]
    case_total = conn.execute("SELECT COUNT(*) AS count FROM test_cases WHERE iteration_id = COALESCE(?, iteration_id)", (iteration_id,)).fetchone()["count"]
    case_ready = conn.execute(
        f"SELECT COUNT(*) AS count FROM test_cases WHERE iteration_id = COALESCE(?, iteration_id) AND review_status IN ({_placeholders(READY_CASE_REVIEW_STATUSES)})",
        (iteration_id, *READY_CASE_REVIEW_STATUSES),
    ).fetchone()["count"]
    bug_open = conn.execute(
        f"SELECT COUNT(*) AS count FROM bugs WHERE iteration_id = COALESCE(?, iteration_id) AND status NOT IN ({_placeholders(CLOSED_BUG_STATUSES)})",
        (iteration_id, *CLOSED_BUG_STATUSES),
    ).fetchone()["count"]
    critical_open = conn.execute(
        f"SELECT COUNT(*) AS count FROM bugs WHERE iteration_id = COALESCE(?, iteration_id) AND severity = 'Critical' AND status NOT IN ({_placeholders(CLOSED_BUG_STATUSES)})",
        (iteration_id, *CLOSED_BUG_STATUSES),
    ).fetchone()["count"]
    requirement_rate = round((req_done / req_total) * 100) if req_total else 0
    case_review_rate = round((case_ready / case_total) * 100) if case_total else 0
    risk_level = "高" if critical_open else ("中" if bug_open else "低")
    can_release = critical_open == 0 and bug_open <= 2 and case_review_rate >= 70
    return {
        "requirementCompletion": requirement_rate,
        "caseReviewRate": case_review_rate,
        "openBugs": bug_open,
        "criticalOpenBugs": critical_open,
        "riskLevel": risk_level,
        "canRelease": can_release,
        "aiSummary": "当前迭代仍需优先关闭 Critical 缺陷并补齐高风险需求的回归证据。" if not can_release else "当前迭代质量稳定，可以进入发布评审。",
        "bugTrend": [7, 6, 5, 5, bug_open],
    }


def release_gate() -> dict:
    with get_connection() as conn:
        iteration = _current_iteration(conn)
        iteration_id = iteration.get("id")
        release = release_quality(conn, iteration_id)
        checks = _release_checks(conn, iteration_id, release)
        regressions = _recent_regressions(conn, iteration_id)
        reports = dicts_from_rows(conn.execute("SELECT * FROM reports ORDER BY id DESC LIMIT 5").fetchall())
        approvals = dicts_from_rows(conn.execute("SELECT * FROM collab_approvals ORDER BY id DESC LIMIT 5").fetchall())
        notifications = dicts_from_rows(conn.execute("SELECT * FROM notifications ORDER BY id DESC LIMIT 5").fetchall())
    return {
        "iteration": iteration,
        "release": release,
        "checks": checks,
        "regressions": regressions,
        "reports": reports,
        "approvals": approvals,
        "notifications": notifications,
    }


def create_release_report(actor: dict) -> dict:
    with get_connection() as conn:
        iteration = _current_iteration(conn)
        release = release_quality(conn, iteration.get("id"))
        pass_rate = _release_pass_rate(release)
        title = f"{iteration.get('name', '当前迭代')} 发布准入报告"
        summary = (
            f"发布结论：{'建议进入审批' if release['canRelease'] else '暂不建议发布'}。"
            f"需求完成率 {release['requirementCompletion']}%，用例评审率 {release['caseReviewRate']}%，"
            f"开放 Bug {release['openBugs']} 个，Critical {release['criticalOpenBugs']} 个。"
        )
        cursor = conn.execute(
            "INSERT INTO reports (title, pass_rate, bug_count, risk_level, ai_summary) VALUES (?, ?, ?, ?, ?)",
            (title, pass_rate, release["openBugs"], release["riskLevel"], summary),
        )
        conn.execute(
            "INSERT INTO notifications (title, content, tone, read) VALUES (?, ?, ?, 0)",
            ("发布报告已生成", f"{actor['name']} 生成了 {title}", "green" if release["canRelease"] else "amber"),
        )
        conn.commit()
        row = conn.execute("SELECT * FROM reports WHERE id = ?", (cursor.lastrowid,)).fetchone()
        return dict_from_row(row)


def create_release_approval(actor: dict) -> dict:
    with get_connection() as conn:
        iteration = _current_iteration(conn)
        release = release_quality(conn, iteration.get("id"))
        title = f"{iteration.get('name', '当前迭代')} 发布审批"
        description = (
            f"发布门禁结论：{'通过基础门禁' if release['canRelease'] else '存在阻塞风险'}；"
            f"风险等级：{release['riskLevel']}；开放 Bug：{release['openBugs']}；"
            f"Critical：{release['criticalOpenBugs']}；AI 建议：{release['aiSummary']}"
        )
        cursor = conn.execute(
            """
            INSERT INTO collab_approvals (title, description, requester, approver, status)
            VALUES (?, ?, ?, ?, ?)
            """,
            (title, description, actor["name"], "研发负责人", "pending"),
        )
        conn.execute(
            "INSERT INTO notifications (title, content, tone, read) VALUES (?, ?, ?, 0)",
            ("发布审批已发起", f"{actor['name']} 发起了 {title}", "blue"),
        )
        conn.commit()
        row = conn.execute("SELECT * FROM collab_approvals WHERE id = ?", (cursor.lastrowid,)).fetchone()
        return dict_from_row(row)


def send_release_notification(actor: dict) -> dict:
    with get_connection() as conn:
        iteration = _current_iteration(conn)
        release = release_quality(conn, iteration.get("id"))
        channel = dict_from_row(conn.execute("SELECT * FROM collab_channels ORDER BY id DESC LIMIT 1").fetchone())
        title = f"{iteration.get('name', '当前迭代')} 发布门禁通知"
        content = (
            f"{actor['name']} 触发发布准入同步。\n"
            f"结论：{'可进入发布审批' if release['canRelease'] else '暂不建议发布'}。\n"
            f"风险：{release['riskLevel']}，开放 Bug：{release['openBugs']}，Critical：{release['criticalOpenBugs']}。"
        )
        message = None
        if channel:
            mode = "mock" if "mock" in channel["webhook_url"] or "example" in channel["webhook_url"] else "live"
            cursor = conn.execute(
                "INSERT INTO collab_messages (channel_id, title, content, send_status, mode) VALUES (?, ?, ?, ?, ?)",
                (channel["id"], title, content, "success", mode),
            )
            message = dict_from_row(conn.execute("SELECT * FROM collab_messages WHERE id = ?", (cursor.lastrowid,)).fetchone())
        conn.execute(
            "INSERT INTO notifications (title, content, tone, read) VALUES (?, ?, ?, 0)",
            ("发布门禁通知已发送", content, "green" if release["canRelease"] else "amber"),
        )
        conn.commit()
        return {
            "status": "mock sent" if channel else "notification only",
            "channel": channel,
            "message": message,
            "release": release,
        }


def _release_checks(conn, iteration_id: int | None, release: dict) -> list[dict]:
    regression_count = conn.execute(
        """
        SELECT COUNT(*) AS count
        FROM bug_regression_runs runs
        JOIN bugs bug ON bug.id = runs.bug_id
        WHERE bug.iteration_id = COALESCE(?, bug.iteration_id)
        """,
        (iteration_id,),
    ).fetchone()["count"]
    passed_regression_count = conn.execute(
        """
        SELECT COUNT(*) AS count
        FROM bug_regression_runs runs
        JOIN bugs bug ON bug.id = runs.bug_id
        WHERE bug.iteration_id = COALESCE(?, bug.iteration_id) AND runs.status = '通过'
        """,
        (iteration_id,),
    ).fetchone()["count"]
    return [
        {
            "key": "requirements",
            "label": "需求已完成或关闭",
            "status": "通过" if release["requirementCompletion"] >= 80 else "关注",
            "value": f"{release['requirementCompletion']}%",
            "description": "核心需求需要完成验收，未完成项会进入发布说明。",
        },
        {
            "key": "cases",
            "label": "测试用例已评审",
            "status": "通过" if release["caseReviewRate"] >= 70 else "阻塞",
            "value": f"{release['caseReviewRate']}%",
            "description": "发布前至少保证主链路和高风险模块用例通过评审。",
        },
        {
            "key": "critical",
            "label": "无开放 Critical Bug",
            "status": "通过" if release["criticalOpenBugs"] == 0 else "阻塞",
            "value": str(release["criticalOpenBugs"]),
            "description": "Critical 缺陷必须回归通过后才能进入发布审批。",
        },
        {
            "key": "regression",
            "label": "回归验证有证据",
            "status": "通过" if regression_count and passed_regression_count == regression_count else "关注",
            "value": f"{passed_regression_count}/{regression_count}",
            "description": "Bug 回归记录会作为发布审批和测试报告的证据。",
        },
    ]


def _recent_regressions(conn, iteration_id: int | None) -> list[dict]:
    rows = conn.execute(
        """
        SELECT runs.*, bug.title AS bug_title, tc.title AS test_case_title
        FROM bug_regression_runs runs
        JOIN bugs bug ON bug.id = runs.bug_id
        JOIN test_cases tc ON tc.id = runs.test_case_id
        WHERE bug.iteration_id = COALESCE(?, bug.iteration_id)
        ORDER BY runs.id DESC
        LIMIT 8
        """,
        (iteration_id,),
    ).fetchall()
    return dicts_from_rows(rows)


def _release_pass_rate(release: dict) -> int:
    base = round((release["requirementCompletion"] * 0.35) + (release["caseReviewRate"] * 0.45) + ((100 if release["criticalOpenBugs"] == 0 else 55) * 0.2))
    penalty = min(release["openBugs"] * 2, 12)
    return max(50, min(99, base - penalty))


def _placeholders(values: tuple[str, ...]) -> str:
    return ",".join("?" for _ in values)
