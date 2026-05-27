# 用途：提供第二阶段扩展能力页面所需的聚合数据。
# 命名原因：phase2_service 表示第二阶段能力页面的业务服务。
from app.database.session import database_backend, dict_from_row, dicts_from_rows, get_connection
from app.services.automation_scheduler_service import list_schedules


def get_profile(user: dict) -> dict:
    with get_connection() as conn:
        row = conn.execute("SELECT * FROM user_profiles WHERE user_id = ?", (user["id"],)).fetchone()
        profile = dict_from_row(row) or {}
    return {
        "id": user["id"],
        "name": user["name"],
        "email": user["email"],
        "role": user["role"],
        "bio": profile.get("bio", "负责 AI 测试、自动化平台和质量效率建设。"),
        "timezone": profile.get("timezone", "Asia/Shanghai"),
        "theme": profile.get("theme", "system"),
        "metrics": {
            "ownedProjects": 6,
            "generatedCases": 248,
            "closedBugs": 43,
            "automationRuns": 128,
        },
        "skills": ["AI 测试设计", "接口自动化", "质量度量", "测试平台建设"],
    }


def schedules() -> list[dict]:
    return list_schedules()


def update_profile(user: dict, payload: dict) -> dict:
    with get_connection() as conn:
        conn.execute(
            "UPDATE users SET name = ?, role = ? WHERE id = ?",
            (payload["name"], payload["role"], user["id"]),
        )
        if database_backend() == "mysql":
            conn.execute(
                """
                INSERT INTO user_profiles (user_id, bio, timezone, theme)
                VALUES (?, ?, ?, ?)
                ON DUPLICATE KEY UPDATE
                    bio = VALUES(bio),
                    timezone = VALUES(timezone),
                    theme = VALUES(theme)
                """,
                (user["id"], payload["bio"], payload["timezone"], payload["theme"]),
            )
        else:
            conn.execute(
                """
                INSERT INTO user_profiles (user_id, bio, timezone, theme)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(user_id) DO UPDATE SET
                    bio = excluded.bio,
                    timezone = excluded.timezone,
                    theme = excluded.theme
                """,
                (user["id"], payload["bio"], payload["timezone"], payload["theme"]),
            )
        conn.commit()
        updated = conn.execute("SELECT * FROM users WHERE id = ?", (user["id"],)).fetchone()
    return get_profile(dict_from_row(updated))


def integrations() -> dict:
    return {
        "openai": {
            "status": "Mock Ready",
            "model": "gpt-4.1-ready",
            "description": "预留 OpenAI API Key、模型选择、提示词模板和调用审计。",
        },
        "cicd": [
            {"name": "GitHub Actions", "status": "待配置", "capability": "PR 质量门禁、自动化回归、报告归档"},
            {"name": "Jenkins", "status": "Mock Connected", "capability": "流水线触发、构建日志分析、失败归因"},
            {"name": "Docker", "status": "模板已生成", "capability": "前后端容器化、本地一键部署"},
        ],
        "automation": [
            {"name": "Selenium", "status": "规划完成", "capability": "Web UI 自动化"},
            {"name": "Appium", "status": "规划完成", "capability": "移动端自动化"},
            {"name": "pytest + requests", "status": "可接入", "capability": "接口自动化执行"},
        ],
    }


def agents() -> list[dict]:
    return [
        {
            "id": 1,
            "name": "需求测试点 Agent",
            "status": "在线",
            "goal": "读取需求描述，生成测试点、风险等级和用例建议。",
            "tools": ["Requirement Analyzer", "Case Generator", "Risk Scorer"],
            "lastRun": "今日 14:20",
        },
        {
            "id": 2,
            "name": "失败日志分析 Agent",
            "status": "在线",
            "goal": "解析自动化失败日志，定位失败阶段并生成修复建议。",
            "tools": ["Log Parser", "Stacktrace Analyzer", "Bug Classifier"],
            "lastRun": "今日 11:05",
        },
        {
            "id": 3,
            "name": "发布风险评估 Agent",
            "status": "待训练",
            "goal": "综合 Bug、用例、报告和变更记录输出发布建议。",
            "tools": ["Quality Trend", "Bug Heatmap", "Release Gate"],
            "lastRun": "昨日 18:30",
        },
    ]


def run_agent(agent_id: int) -> dict:
    item = next((agent for agent in agents() if agent["id"] == agent_id), agents()[0])
    return {
        **item,
        "status": "运行完成",
        "result": "已生成 12 条测试建议、4 个高风险场景和 1 条发布阻塞提醒。",
    }


def schedules() -> list[dict]:
    return [
        {"id": 1, "name": "每日核心 API 冒烟", "cron": "0 9 * * *", "status": "启用", "target": "pytest smoke"},
        {"id": 2, "name": "每晚支付链路回归", "cron": "0 2 * * *", "status": "启用", "target": "payment regression"},
        {"id": 3, "name": "周五发布风险报告", "cron": "0 17 * * 5", "status": "暂停", "target": "release report"},
    ]


def files() -> list[dict]:
    with get_connection() as conn:
        return dicts_from_rows(conn.execute("SELECT * FROM files ORDER BY id DESC").fetchall())


def mock_upload(payload: dict) -> dict:
    with get_connection() as conn:
        cursor = conn.execute(
            "INSERT INTO files (name, category, status, size) VALUES (?, ?, ?, ?)",
            (payload["name"], payload["category"], "已解析", "128 KB"),
        )
        conn.commit()
        row = conn.execute("SELECT * FROM files WHERE id = ?", (cursor.lastrowid,)).fetchone()
    return dict_from_row(row)


def collaboration() -> dict:
    return {
        "members": [
            {"name": "Alex Chen", "role": "Owner", "status": "在线"},
            {"name": "Mia", "role": "测试工程师", "status": "在线"},
            {"name": "Leo", "role": "开发负责人", "status": "离线"},
            {"name": "Nora", "role": "产品经理", "status": "在线"},
        ],
        "activities": [
            "Mia 关闭了引用来源为空 Bug",
            "Leo 更新了退款幂等修复状态",
            "AI Agent 生成了灰度风险建议",
        ],
    }


def permissions() -> list[dict]:
    return [
        {"role": "Owner", "scope": "全部项目、成员、集成、报告导出", "users": 1},
        {"role": "测试工程师", "scope": "需求、用例、Bug、自动化执行", "users": 4},
        {"role": "开发负责人", "scope": "Bug 状态、日志分析、CI/CD 结果", "users": 2},
        {"role": "只读访客", "scope": "Dashboard、报告查看", "users": 6},
    ]


def devops() -> dict:
    return {
        "docker": {"frontend": "Dockerfile.frontend", "backend": "Dockerfile.backend", "compose": "docker-compose.yml"},
        "pipelines": [
            {"name": "CI Build", "status": "通过", "steps": ["install", "lint", "test", "build"]},
            {"name": "Nightly Regression", "status": "警告", "steps": ["seed", "api-test", "ui-test", "report"]},
        ],
    }


def mobile_automation() -> dict:
    return {
        "selenium": {"status": "Ready for integration", "scenarios": ["登录回归", "报告筛选", "Bug 状态流转"]},
        "appium": {"status": "Ready for integration", "devices": ["Android 14", "iOS 18 Simulator"]},
        "coverage": [72, 78, 84, 89],
    }


def schedules() -> list[dict]:
    return list_schedules()
