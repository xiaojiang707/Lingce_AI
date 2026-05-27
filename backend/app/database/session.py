# 用途：管理 SQLite/MySQL 数据库连接、表结构初始化、数据转换和演示数据种子。
# 命名原因：session 表示数据库连接会话和上下文管理，是数据库层常见命名。
import os
import sqlite3
from datetime import date, datetime
from pathlib import Path
from typing import Any, Iterable


BASE_DIR = Path(__file__).resolve().parents[2]
PROJECT_DIR = BASE_DIR.parent
DB_PATH = BASE_DIR / "aitestflow.db"


def _load_local_env() -> None:
    for env_file in (BASE_DIR / ".env", PROJECT_DIR / ".env"):
        if not env_file.exists():
            continue
        for raw_line in env_file.read_text(encoding="utf-8").splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


_load_local_env()


def database_backend() -> str:
    return os.getenv("DB_BACKEND", "sqlite").strip().lower()


def get_connection():
    if database_backend() == "mysql":
        return MySQLConnection()
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    return connection


def dict_from_row(row: Any | None) -> dict[str, Any] | None:
    if row is None:
        return None
    if isinstance(row, dict):
        return {key: _normalize_value(value) for key, value in row.items()}
    return {key: _normalize_value(row[key]) for key in row.keys()}


def dicts_from_rows(rows: Iterable[Any]) -> list[dict[str, Any]]:
    return [dict_from_row(row) or {} for row in rows]


def _normalize_value(value: Any) -> Any:
    if isinstance(value, datetime):
        return value.strftime("%Y-%m-%d %H:%M:%S")
    if isinstance(value, date):
        return value.isoformat()
    return value


class MySQLConnection:
    def __init__(self) -> None:
        try:
            import pymysql
            from pymysql.cursors import DictCursor
        except ImportError as exc:
            raise RuntimeError("MySQL mode requires PyMySQL. Run: pip install PyMySQL") from exc

        self._connection = pymysql.connect(
            host=os.getenv("MYSQL_HOST", "127.0.0.1"),
            port=int(os.getenv("MYSQL_PORT", "3306")),
            user=os.getenv("MYSQL_USER", "aitestflow_user"),
            password=os.getenv("MYSQL_PASSWORD", "AITestFlow@local2026"),
            database=os.getenv("MYSQL_DATABASE", "aitestflow"),
            charset="utf8mb4",
            autocommit=False,
            cursorclass=DictCursor,
        )

    def execute(self, sql: str, params: Iterable[Any] | None = None):
        cursor = self._connection.cursor()
        cursor.execute(_prepare_mysql_sql(sql), tuple(params or ()))
        return cursor

    def executemany(self, sql: str, params: Iterable[Iterable[Any]]):
        cursor = self._connection.cursor()
        cursor.executemany(_prepare_mysql_sql(sql), list(params))
        return cursor

    def executescript(self, script: str) -> None:
        for statement in _split_sql_script(script):
            self.execute(statement)

    def commit(self) -> None:
        self._connection.commit()

    def rollback(self) -> None:
        self._connection.rollback()

    def close(self) -> None:
        self._connection.close()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        if exc_type:
            self.rollback()
        else:
            self.commit()
        self.close()


def initialize_database() -> None:
    with get_connection() as conn:
        if database_backend() == "mysql":
            for statement in _mysql_schema():
                conn.execute(statement)
        else:
            conn.executescript(SQLITE_SCHEMA)

        _ensure_column(conn, "users", "password_hash", "TEXT")
        _ensure_column(conn, "users", "auth_provider", "TEXT NOT NULL DEFAULT 'password'")
        _ensure_column(conn, "users", "is_active", "INTEGER NOT NULL DEFAULT 1")
        _ensure_column(conn, "users", "last_login_at", "TEXT")
        _ensure_column(conn, "requirements", "iteration_id", "INTEGER")
        _ensure_column(conn, "requirements", "module_id", "INTEGER")
        _ensure_column(conn, "requirements", "owner", "TEXT NOT NULL DEFAULT 'Alex Chen'")
        _ensure_column(conn, "requirements", "acceptance_criteria", "TEXT NOT NULL DEFAULT '完成主流程、异常流、权限和可观测性验收。'")
        _ensure_column(conn, "requirements", "risk_score", "INTEGER NOT NULL DEFAULT 68")
        _ensure_column(conn, "test_cases", "requirement_id", "INTEGER")
        _ensure_column(conn, "test_cases", "case_type", "TEXT NOT NULL DEFAULT '功能'")
        _ensure_column(conn, "test_cases", "review_status", "TEXT NOT NULL DEFAULT '待评审'")
        _ensure_column(conn, "test_cases", "module_id", "INTEGER")
        _ensure_column(conn, "test_cases", "iteration_id", "INTEGER")
        _ensure_column(conn, "bugs", "requirement_id", "INTEGER")
        _ensure_column(conn, "bugs", "test_case_id", "INTEGER")
        _ensure_column(conn, "bugs", "iteration_id", "INTEGER")
        _ensure_column(conn, "bugs", "environment", "TEXT NOT NULL DEFAULT 'staging'")
        _ensure_column(conn, "bugs", "reopen_count", "INTEGER NOT NULL DEFAULT 0")
        _ensure_column(conn, "bugs", "fix_version", "TEXT NOT NULL DEFAULT 'Sprint 12'")
        _ensure_column(conn, "files", "original_name", "TEXT")
        _ensure_column(conn, "files", "stored_name", "TEXT")
        _ensure_column(conn, "files", "storage_path", "TEXT")
        _ensure_column(conn, "files", "content_type", "TEXT")
        _ensure_column(conn, "files", "hash_sha256", "TEXT")
        _ensure_column(conn, "files", "entity_type", "TEXT")
        _ensure_column(conn, "files", "entity_id", "INTEGER")
        _ensure_column(conn, "files", "parsed_text", "TEXT")
        _ensure_column(conn, "files", "parsed_status", "TEXT NOT NULL DEFAULT '未解析'")
        _ensure_column(conn, "files", "uploaded_by", "TEXT")
        _ensure_column(conn, "files", "parse_error", "TEXT")
        _ensure_column(conn, "files", "summary", "TEXT")
        _ensure_column(conn, "files", "page_count", "INTEGER NOT NULL DEFAULT 0")
        _ensure_column(conn, "files", "sheet_count", "INTEGER NOT NULL DEFAULT 0")
        _ensure_column(conn, "files", "line_count", "INTEGER NOT NULL DEFAULT 0")
        _ensure_column(conn, "files", "metadata_json", "TEXT")
        _ensure_column(conn, "files", "ai_summary", "TEXT")
        _ensure_column(conn, "files", "ai_risk_level", "TEXT")
        _ensure_column(conn, "files", "ai_suggestions_json", "TEXT")
        _ensure_column(conn, "files", "ai_analyzed_at", "TEXT")
        _ensure_column(conn, "reports", "scope_type", "TEXT NOT NULL DEFAULT 'all'")
        _ensure_column(conn, "reports", "scope_id", "INTEGER")

        if os.getenv("AITESTFLOW_SEED_DEMO_DATA", "true" if database_backend() == "sqlite" else "false").lower() == "true":
            _seed_database(conn)
            _seed_enterprise_workflow(conn)
        conn.commit()


def _ensure_column(conn, table: str, column: str, definition: str) -> None:
    if database_backend() == "mysql":
        row = conn.execute(
            """
            SELECT COLUMN_NAME
            FROM INFORMATION_SCHEMA.COLUMNS
            WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = ? AND COLUMN_NAME = ?
            """,
            (table, column),
        ).fetchone()
        if not row:
            conn.execute(f"ALTER TABLE `{table}` ADD COLUMN `{column}` {_mysql_column_definition(definition)}")
        return

    columns = [row["name"] for row in conn.execute(f"PRAGMA table_info({table})").fetchall()]
    if column not in columns:
        conn.execute(f"ALTER TABLE {table} ADD COLUMN {column} {definition}")


def _seed_database(conn) -> None:
    user_count = conn.execute("SELECT COUNT(*) AS count FROM users").fetchone()["count"]
    if user_count:
        return

    conn.execute(
        "INSERT INTO users (name, email, role) VALUES (?, ?, ?)",
        ("Alex Chen", "demo@aitestflow.local", "AI Test Engineer"),
    )
    conn.executemany(
        "INSERT INTO projects (name, description, status) VALUES (?, ?, ?)",
        [
            ("AI 客服平台", "覆盖智能问答、知识库召回和人工转接流程。", "进行中"),
            ("移动端支付链路", "验证下单、支付、退款和风控拦截核心链路。", "高风险"),
            ("数据看板重构", "升级指标体系、权限视图和导出体验。", "已完成"),
        ],
    )
    conn.executemany(
        "INSERT INTO requirements (title, priority, module, description, status) VALUES (?, ?, ?, ?, ?)",
        [
            ("知识库答案引用来源", "P0", "AI Chat", "回答需要展示引用来源和置信度。", "分析中"),
            ("支付失败自动重试", "P1", "支付中心", "弱网或网关超时时支持有限次重试。", "待评审"),
            ("报告导出权限控制", "P2", "测试报告", "不同角色只能导出授权项目报告。", "已拆解"),
        ],
    )
    conn.executemany(
        "INSERT INTO test_cases (title, precondition, steps, expected_result, priority, status) VALUES (?, ?, ?, ?, ?, ?)",
        [
            ("AI 回答展示引用来源", "用户已登录并存在知识库文档", "提问包含知识库事实的问题\n查看回答底部引用", "回答展示来源文档、段落和置信度", "P0", "通过"),
            ("支付超时后自动重试", "测试网关配置第一次超时", "创建订单\n发起支付\n观察重试请求", "系统最多重试 2 次并记录完整日志", "P1", "待执行"),
            ("Bug 风险等级 AI 判断", "存在高严重级别 Bug", "打开 Bug 详情\n点击 AI 分析", "返回风险等级、影响范围和修复建议", "P1", "通过"),
        ],
    )
    conn.executemany(
        "INSERT INTO bugs (title, description, severity, status, assignee) VALUES (?, ?, ?, ?, ?)",
        [
            ("引用来源偶发为空", "AI 回答命中知识库但引用组件未渲染。", "High", "处理中", "Mia"),
            ("退款回调重复触发", "支付回调重放时退款状态被二次更新。", "Critical", "待修复", "Leo"),
            ("报告筛选条件丢失", "刷新页面后模块筛选条件恢复默认。", "Medium", "已验证", "Nora"),
        ],
    )
    conn.executemany(
        "INSERT INTO automation_tasks (name, target, status, pass_rate, duration, last_run, logs) VALUES (?, ?, ?, ?, ?, ?, ?)",
        [
            ("核心 API 冒烟测试", "https://api.demo.local", "通过", 96, "2m 18s", "今日 10:20", "[PASS] 登录接口\n[PASS] 项目列表\n[PASS] AI 分析接口"),
            ("支付链路回归", "payment-suite", "警告", 88, "5m 42s", "今日 09:40", "[PASS] 创建订单\n[FAIL] 退款幂等校验"),
            ("AI 助手接口巡检", "ai-assistant", "通过", 100, "1m 03s", "昨日 18:12", "[PASS] chat mock\n[PASS] requirement analysis"),
        ],
    )
    conn.executemany(
        "INSERT INTO reports (title, pass_rate, bug_count, risk_level, ai_summary) VALUES (?, ?, ?, ?, ?)",
        [
            ("AI 客服平台 Sprint 12 测试报告", 94, 5, "中", "整体质量稳定，主要风险集中在知识库引用展示和低置信度回答兜底策略。"),
            ("支付链路灰度前回归报告", 88, 7, "高", "退款幂等与弱网重试仍需重点关注，建议阻塞灰度直到 Critical Bug 关闭。"),
            ("数据看板发布验证报告", 98, 2, "低", "核心筛选、权限和导出链路通过，剩余问题不影响发布。"),
        ],
    )
    conn.execute(
        "INSERT INTO user_profiles (user_id, bio, timezone, theme) VALUES (?, ?, ?, ?)",
        (1, "负责 AI 测试平台、自动化体系和质量效率建设。", "Asia/Shanghai", "system"),
    )
    conn.executemany(
        "INSERT INTO files (name, category, status, size) VALUES (?, ?, ?, ?)",
        [
            ("payment-failure.log", "失败日志", "已解析", "96 KB"),
            ("release-risk.xlsx", "测试报告", "已归档", "240 KB"),
            ("android-smoke.apk", "移动测试包", "待执行", "42 MB"),
        ],
    )


def _seed_enterprise_workflow(conn) -> None:
    if conn.execute("SELECT COUNT(*) AS count FROM products").fetchone()["count"] == 0:
        conn.execute(
            "INSERT INTO products (name, version, owner, status, description) VALUES (?, ?, ?, ?, ?)",
            ("AI 客服平台", "v2.8", "Mia", "进行中", "企业知识库问答、低置信度兜底和人工转接的一体化产品。"),
        )
        product_id = conn.execute("SELECT id FROM products ORDER BY id LIMIT 1").fetchone()["id"]
        conn.executemany(
            "INSERT INTO modules (product_id, name, owner, status, description) VALUES (?, ?, ?, ?, ?)",
            [
                (product_id, "AI Chat", "Mia", "活跃", "负责智能问答、引用来源、置信度和安全兜底。"),
                (product_id, "测试报告", "Nora", "活跃", "负责质量报告、风险分析和发布准入。"),
                (product_id, "工作流引擎", "Leo", "规划中", "负责需求、用例、缺陷状态流和协作审计。"),
            ],
        )
        conn.execute(
            """
            INSERT INTO iterations (product_id, name, version, owner, start_date, end_date, status, goal)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (product_id, "Sprint 12", "v2.8.0", "Alex Chen", "2026-05-20", "2026-06-02", "测试中", "完成引用来源、需求追踪和发布风险闭环。"),
        )

    iteration = conn.execute("SELECT id FROM iterations ORDER BY id LIMIT 1").fetchone()
    module = conn.execute("SELECT id FROM modules WHERE name = ? ORDER BY id LIMIT 1", ("AI Chat",)).fetchone()
    if not iteration or not module:
        return
    iteration_id = iteration["id"]
    module_id = module["id"]
    conn.execute(
        """
        UPDATE requirements
        SET iteration_id = COALESCE(iteration_id, ?),
            module_id = COALESCE(module_id, ?),
            owner = CASE WHEN owner = '' THEN 'Mia' ELSE owner END,
            status = CASE WHEN status = '分析中' THEN '测试中' ELSE status END,
            acceptance_criteria = CASE WHEN acceptance_criteria = '' THEN '回答展示来源文档、段落、置信度，低置信度时触发兜底策略。' ELSE acceptance_criteria END,
            risk_score = CASE WHEN risk_score < 70 THEN 86 ELSE risk_score END
        WHERE id = 1
        """,
        (iteration_id, module_id),
    )
    conn.execute(
        """
        UPDATE test_cases
        SET iteration_id = COALESCE(iteration_id, ?),
            module_id = COALESCE(module_id, ?),
            requirement_id = COALESCE(requirement_id, 1),
            case_type = CASE WHEN case_type = '' THEN '功能' ELSE case_type END,
            review_status = CASE WHEN review_status = '' THEN '已通过' ELSE review_status END
        WHERE id = 1
        """,
        (iteration_id, module_id),
    )
    conn.execute(
        """
        UPDATE bugs
        SET iteration_id = COALESCE(iteration_id, ?),
            requirement_id = COALESCE(requirement_id, 1),
            test_case_id = COALESCE(test_case_id, 1),
            environment = CASE WHEN environment = '' THEN 'staging' ELSE environment END,
            fix_version = CASE WHEN fix_version = '' THEN 'v2.8.0' ELSE fix_version END
        WHERE id = 1
        """,
        (iteration_id,),
    )


TABLE_DEFINITIONS = [
    ("users", [
        "id INTEGER PRIMARY KEY AUTOINCREMENT",
        "name TEXT NOT NULL",
        "email TEXT NOT NULL UNIQUE",
        "role TEXT NOT NULL DEFAULT 'AI Test Engineer'",
        "password_hash TEXT",
        "auth_provider TEXT NOT NULL DEFAULT 'password'",
        "is_active INTEGER NOT NULL DEFAULT 1",
        "last_login_at TEXT",
        "created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP",
    ]),
    ("projects", ["id INTEGER PRIMARY KEY AUTOINCREMENT", "name TEXT NOT NULL", "description TEXT NOT NULL", "status TEXT NOT NULL", "created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP"]),
    ("products", ["id INTEGER PRIMARY KEY AUTOINCREMENT", "name TEXT NOT NULL", "version TEXT NOT NULL", "owner TEXT NOT NULL", "status TEXT NOT NULL", "description TEXT NOT NULL", "created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP"]),
    ("iterations", ["id INTEGER PRIMARY KEY AUTOINCREMENT", "product_id INTEGER NOT NULL", "name TEXT NOT NULL", "version TEXT NOT NULL", "owner TEXT NOT NULL", "start_date TEXT NOT NULL", "end_date TEXT NOT NULL", "status TEXT NOT NULL", "goal TEXT NOT NULL", "created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP"]),
    ("modules", ["id INTEGER PRIMARY KEY AUTOINCREMENT", "product_id INTEGER NOT NULL", "name TEXT NOT NULL", "owner TEXT NOT NULL", "status TEXT NOT NULL", "description TEXT NOT NULL", "created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP"]),
    ("requirements", ["id INTEGER PRIMARY KEY AUTOINCREMENT", "title TEXT NOT NULL", "priority TEXT NOT NULL", "module TEXT NOT NULL", "description TEXT NOT NULL", "status TEXT NOT NULL DEFAULT '待评审'", "iteration_id INTEGER", "module_id INTEGER", "owner TEXT NOT NULL DEFAULT 'Alex Chen'", "acceptance_criteria TEXT NOT NULL DEFAULT '完成主流程、异常流、权限和可观测性验收。'", "risk_score INTEGER NOT NULL DEFAULT 68", "created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP"]),
    ("test_cases", ["id INTEGER PRIMARY KEY AUTOINCREMENT", "title TEXT NOT NULL", "precondition TEXT NOT NULL", "steps TEXT NOT NULL", "expected_result TEXT NOT NULL", "priority TEXT NOT NULL", "status TEXT NOT NULL DEFAULT '待执行'", "requirement_id INTEGER", "case_type TEXT NOT NULL DEFAULT '功能'", "review_status TEXT NOT NULL DEFAULT '待评审'", "module_id INTEGER", "iteration_id INTEGER", "created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP"]),
    ("bugs", ["id INTEGER PRIMARY KEY AUTOINCREMENT", "title TEXT NOT NULL", "description TEXT NOT NULL", "severity TEXT NOT NULL", "status TEXT NOT NULL", "assignee TEXT NOT NULL", "requirement_id INTEGER", "test_case_id INTEGER", "iteration_id INTEGER", "environment TEXT NOT NULL DEFAULT 'staging'", "reopen_count INTEGER NOT NULL DEFAULT 0", "fix_version TEXT NOT NULL DEFAULT 'Sprint 12'", "created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP"]),
    ("automation_tasks", ["id INTEGER PRIMARY KEY AUTOINCREMENT", "name TEXT NOT NULL", "target TEXT NOT NULL", "status TEXT NOT NULL", "pass_rate INTEGER NOT NULL", "duration TEXT NOT NULL", "last_run TEXT NOT NULL", "logs TEXT NOT NULL"]),
    ("reports", ["id INTEGER PRIMARY KEY AUTOINCREMENT", "title TEXT NOT NULL", "pass_rate INTEGER NOT NULL", "bug_count INTEGER NOT NULL", "risk_level TEXT NOT NULL", "ai_summary TEXT NOT NULL", "scope_type TEXT NOT NULL DEFAULT 'all'", "scope_id INTEGER", "created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP"]),
    ("user_profiles", ["user_id INTEGER PRIMARY KEY", "bio TEXT NOT NULL", "timezone TEXT NOT NULL", "theme TEXT NOT NULL"]),
    ("files", ["id INTEGER PRIMARY KEY AUTOINCREMENT", "name TEXT NOT NULL", "category TEXT NOT NULL", "status TEXT NOT NULL", "size TEXT NOT NULL", "original_name TEXT", "stored_name TEXT", "storage_path TEXT", "content_type TEXT", "hash_sha256 TEXT", "entity_type TEXT", "entity_id INTEGER", "parsed_text TEXT", "parsed_status TEXT NOT NULL DEFAULT '未解析'", "uploaded_by TEXT", "parse_error TEXT", "summary TEXT", "page_count INTEGER NOT NULL DEFAULT 0", "sheet_count INTEGER NOT NULL DEFAULT 0", "line_count INTEGER NOT NULL DEFAULT 0", "metadata_json TEXT", "ai_summary TEXT", "ai_risk_level TEXT", "ai_suggestions_json TEXT", "ai_analyzed_at TEXT", "created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP"]),
    ("automation_runs", ["id INTEGER PRIMARY KEY AUTOINCREMENT", "task_id INTEGER NOT NULL", "task_name TEXT NOT NULL", "status TEXT NOT NULL", "pass_rate INTEGER NOT NULL", "duration TEXT NOT NULL", "logs TEXT NOT NULL", "created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP"]),
    ("automation_schedules", ["id INTEGER PRIMARY KEY AUTOINCREMENT", "task_id INTEGER NOT NULL", "name TEXT NOT NULL", "mode TEXT NOT NULL", "interval_minutes INTEGER NOT NULL DEFAULT 1440", "weekday INTEGER", "run_time TEXT NOT NULL DEFAULT '09:00'", "enabled INTEGER NOT NULL DEFAULT 1", "status TEXT NOT NULL DEFAULT '启用'", "retry_limit INTEGER NOT NULL DEFAULT 1", "retry_delay_minutes INTEGER NOT NULL DEFAULT 5", "retry_count INTEGER NOT NULL DEFAULT 0", "next_run_at TEXT", "last_run_at TEXT", "last_status TEXT NOT NULL DEFAULT '未执行'", "created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP"]),
    ("automation_schedule_runs", ["id INTEGER PRIMARY KEY AUTOINCREMENT", "schedule_id INTEGER NOT NULL", "task_id INTEGER NOT NULL", "automation_run_id INTEGER", "status TEXT NOT NULL", "attempt INTEGER NOT NULL DEFAULT 1", "log TEXT NOT NULL", "started_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP", "finished_at TEXT"]),
    ("notifications", ["id INTEGER PRIMARY KEY AUTOINCREMENT", "title TEXT NOT NULL", "content TEXT NOT NULL", "tone TEXT NOT NULL", "read INTEGER NOT NULL DEFAULT 0", "created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP"]),
    ("comments", ["id INTEGER PRIMARY KEY AUTOINCREMENT", "entity_type TEXT NOT NULL", "entity_id INTEGER NOT NULL", "author TEXT NOT NULL", "content TEXT NOT NULL", "created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP"]),
    ("organizations", ["id INTEGER PRIMARY KEY AUTOINCREMENT", "name TEXT NOT NULL", "domain TEXT NOT NULL", "plan TEXT NOT NULL", "created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP"]),
    ("teams", ["id INTEGER PRIMARY KEY AUTOINCREMENT", "organization_id INTEGER NOT NULL", "name TEXT NOT NULL", "description TEXT NOT NULL", "created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP"]),
    ("roles", ["id INTEGER PRIMARY KEY AUTOINCREMENT", "key TEXT NOT NULL UNIQUE", "name TEXT NOT NULL", "description TEXT NOT NULL", "permissions TEXT NOT NULL"]),
    ("organization_members", ["id INTEGER PRIMARY KEY AUTOINCREMENT", "organization_id INTEGER NOT NULL", "user_id INTEGER NOT NULL", "team_id INTEGER NOT NULL", "role_key TEXT NOT NULL", "status TEXT NOT NULL", "created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP"]),
    ("project_members", ["id INTEGER PRIMARY KEY AUTOINCREMENT", "project_id INTEGER NOT NULL", "user_id INTEGER NOT NULL", "project_role TEXT NOT NULL", "created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP"]),
    ("work_tool_connections", ["id INTEGER PRIMARY KEY AUTOINCREMENT", "provider TEXT NOT NULL", "name TEXT NOT NULL", "base_url TEXT NOT NULL", "project_key TEXT NOT NULL", "auth_type TEXT NOT NULL", "token_mask TEXT NOT NULL", "status TEXT NOT NULL", "created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP"]),
    ("work_tool_items", ["id INTEGER PRIMARY KEY AUTOINCREMENT", "connection_id INTEGER NOT NULL", "external_key TEXT NOT NULL", "title TEXT NOT NULL", "item_type TEXT NOT NULL", "status TEXT NOT NULL", "priority TEXT NOT NULL", "assignee TEXT NOT NULL", "description TEXT NOT NULL", "raw_url TEXT NOT NULL", "imported INTEGER NOT NULL DEFAULT 0", "imported_target_type TEXT", "imported_target_id INTEGER", "created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP"]),
    ("work_tool_sync_runs", ["id INTEGER PRIMARY KEY AUTOINCREMENT", "connection_id INTEGER NOT NULL", "status TEXT NOT NULL", "imported_count INTEGER NOT NULL", "message TEXT NOT NULL", "created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP"]),
    ("devops_repositories", ["id INTEGER PRIMARY KEY AUTOINCREMENT", "provider TEXT NOT NULL", "name TEXT NOT NULL", "repo_url TEXT NOT NULL", "default_branch TEXT NOT NULL", "token_mask TEXT NOT NULL", "status TEXT NOT NULL", "created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP"]),
    ("devops_pipelines", ["id INTEGER PRIMARY KEY AUTOINCREMENT", "repository_id INTEGER NOT NULL", "name TEXT NOT NULL", "provider TEXT NOT NULL", "trigger_type TEXT NOT NULL", "config_ref TEXT NOT NULL", "status TEXT NOT NULL", "created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP"]),
    ("devops_builds", ["id INTEGER PRIMARY KEY AUTOINCREMENT", "pipeline_id INTEGER NOT NULL", "build_number INTEGER NOT NULL", "status TEXT NOT NULL", "commit_sha TEXT NOT NULL", "branch TEXT NOT NULL", "duration TEXT NOT NULL", "pass_rate INTEGER NOT NULL", "log TEXT NOT NULL", "created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP"]),
    ("execution_environments", ["id INTEGER PRIMARY KEY AUTOINCREMENT", "name TEXT NOT NULL", "runner_type TEXT NOT NULL", "base_url TEXT NOT NULL", "capabilities TEXT NOT NULL", "status TEXT NOT NULL", "created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP"]),
    ("test_suites", ["id INTEGER PRIMARY KEY AUTOINCREMENT", "name TEXT NOT NULL", "framework TEXT NOT NULL", "suite_type TEXT NOT NULL", "command TEXT NOT NULL", "case_count INTEGER NOT NULL", "created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP"]),
    ("test_plans", ["id INTEGER PRIMARY KEY AUTOINCREMENT", "name TEXT NOT NULL", "environment_id INTEGER NOT NULL", "suite_id INTEGER NOT NULL", "schedule TEXT NOT NULL", "owner TEXT NOT NULL", "status TEXT NOT NULL", "created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP"]),
    ("test_runs", ["id INTEGER PRIMARY KEY AUTOINCREMENT", "plan_id INTEGER NOT NULL", "status TEXT NOT NULL", "pass_rate INTEGER NOT NULL", "total_cases INTEGER NOT NULL", "passed_cases INTEGER NOT NULL", "failed_cases INTEGER NOT NULL", "duration TEXT NOT NULL", "log TEXT NOT NULL", "created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP"]),
    ("test_run_results", ["id INTEGER PRIMARY KEY AUTOINCREMENT", "run_id INTEGER NOT NULL", "case_title TEXT NOT NULL", "status TEXT NOT NULL", "duration TEXT NOT NULL", "error_message TEXT NOT NULL", "created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP"]),
    ("bug_regression_runs", ["id INTEGER PRIMARY KEY AUTOINCREMENT", "bug_id INTEGER NOT NULL", "test_case_id INTEGER NOT NULL", "status TEXT NOT NULL", "pass_rate INTEGER NOT NULL", "executor TEXT NOT NULL", "log TEXT NOT NULL", "ai_summary TEXT NOT NULL", "created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP"]),
    ("ai_providers", ["id INTEGER PRIMARY KEY AUTOINCREMENT", "name TEXT NOT NULL", "provider_type TEXT NOT NULL", "base_url TEXT NOT NULL", "model TEXT NOT NULL", "api_key_mask TEXT NOT NULL", "fallback_provider TEXT NOT NULL", "status TEXT NOT NULL", "created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP"]),
    ("prompt_templates", ["id INTEGER PRIMARY KEY AUTOINCREMENT", "name TEXT NOT NULL", "scenario TEXT NOT NULL", "system_prompt TEXT NOT NULL", "user_prompt TEXT NOT NULL", "version TEXT NOT NULL", "status TEXT NOT NULL", "created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP"]),
    ("ai_invocations", ["id INTEGER PRIMARY KEY AUTOINCREMENT", "provider_id INTEGER NOT NULL", "template_id INTEGER NOT NULL", "scenario TEXT NOT NULL", "input_hash TEXT NOT NULL", "output_text TEXT NOT NULL", "status TEXT NOT NULL", "prompt_tokens INTEGER NOT NULL", "completion_tokens INTEGER NOT NULL", "total_tokens INTEGER NOT NULL", "latency_ms INTEGER NOT NULL", "actor TEXT NOT NULL", "created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP"]),
    ("ai_audit_logs", ["id INTEGER PRIMARY KEY AUTOINCREMENT", "actor TEXT NOT NULL", "action TEXT NOT NULL", "detail TEXT NOT NULL", "created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP"]),
    ("auth_audit_logs", ["id INTEGER PRIMARY KEY AUTOINCREMENT", "user_id INTEGER", "email TEXT NOT NULL", "event TEXT NOT NULL", "success INTEGER NOT NULL", "ip_address TEXT NOT NULL", "user_agent TEXT NOT NULL", "detail TEXT NOT NULL", "created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP"]),
    ("collab_channels", ["id INTEGER PRIMARY KEY AUTOINCREMENT", "provider TEXT NOT NULL", "name TEXT NOT NULL", "webhook_url TEXT NOT NULL", "secret_mask TEXT NOT NULL", "status TEXT NOT NULL", "created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP"]),
    ("collab_alert_rules", ["id INTEGER PRIMARY KEY AUTOINCREMENT", "name TEXT NOT NULL", "event_type TEXT NOT NULL", "channel_id INTEGER NOT NULL", "severity TEXT NOT NULL", "enabled INTEGER NOT NULL", "created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP"]),
    ("collab_messages", ["id INTEGER PRIMARY KEY AUTOINCREMENT", "channel_id INTEGER NOT NULL", "title TEXT NOT NULL", "content TEXT NOT NULL", "send_status TEXT NOT NULL", "mode TEXT NOT NULL", "created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP"]),
    ("collab_approvals", ["id INTEGER PRIMARY KEY AUTOINCREMENT", "title TEXT NOT NULL", "description TEXT NOT NULL", "requester TEXT NOT NULL", "approver TEXT NOT NULL", "status TEXT NOT NULL", "created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP"]),
]


SQLITE_SCHEMA = "\n\n".join(f"CREATE TABLE IF NOT EXISTS {table} (\n    {', '.join(columns)}\n);" for table, columns in TABLE_DEFINITIONS)


def _mysql_schema() -> list[str]:
    return [
        f"CREATE TABLE IF NOT EXISTS `{table}` (\n    {', '.join(_mysql_column_definition(column) for column in columns)}\n) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci"
        for table, columns in TABLE_DEFINITIONS
    ]


def _mysql_column_definition(definition: str) -> str:
    converted = definition
    if " TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP" in converted:
        return converted.replace(" TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP", " TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP")
    converted = converted.replace("INTEGER PRIMARY KEY AUTOINCREMENT", "INT AUTO_INCREMENT PRIMARY KEY")
    converted = converted.replace("INTEGER PRIMARY KEY", "INT PRIMARY KEY")
    converted = converted.replace(" INTEGER", " INT")
    converted = converted.replace("TEXT NOT NULL UNIQUE", "VARCHAR(255) NOT NULL UNIQUE")
    converted = converted.replace("TEXT NOT NULL DEFAULT", "VARCHAR(255) NOT NULL DEFAULT")
    if converted.startswith("TEXT NOT NULL DEFAULT"):
        converted = converted.replace("TEXT NOT NULL DEFAULT", "VARCHAR(255) NOT NULL DEFAULT", 1)
    converted = converted.replace("TEXT NOT NULL", "TEXT NOT NULL")
    if converted.startswith("email TEXT"):
        converted = converted.replace("email TEXT", "email VARCHAR(255)", 1)
    if converted.startswith("key TEXT"):
        converted = converted.replace("key TEXT", "`key` VARCHAR(255)", 1)
    if converted.startswith("key VARCHAR"):
        converted = converted.replace("key VARCHAR", "`key` VARCHAR", 1)
    if converted.startswith("read "):
        converted = converted.replace("read ", "`read` ", 1)
    return converted


def _prepare_mysql_sql(sql: str) -> str:
    converted = _convert_placeholders(sql)
    converted = converted.replace("INSERT INTO roles (key,", "INSERT INTO roles (`key`,")
    converted = converted.replace("WHERE key = ", "WHERE `key` = ")
    converted = converted.replace("SELECT * FROM roles WHERE key", "SELECT * FROM roles WHERE `key`")
    converted = converted.replace("INSERT INTO notifications (title, content, tone, read)", "INSERT INTO notifications (title, content, tone, `read`)")
    converted = converted.replace("UPDATE notifications SET read = ", "UPDATE notifications SET `read` = ")
    converted = converted.replace(" notice.read", " notice.`read`")
    return converted


def _convert_placeholders(sql: str) -> str:
    result: list[str] = []
    in_single = False
    in_double = False
    index = 0
    while index < len(sql):
        char = sql[index]
        if char == "'" and not in_double:
            in_single = not in_single
        elif char == '"' and not in_single:
            in_double = not in_double
        if char == "?" and not in_single and not in_double:
            result.append("%s")
        else:
            result.append(char)
        index += 1
    return "".join(result)


def _split_sql_script(script: str) -> list[str]:
    statements: list[str] = []
    current: list[str] = []
    in_single = False
    in_double = False
    for char in script:
        if char == "'" and not in_double:
            in_single = not in_single
        elif char == '"' and not in_single:
            in_double = not in_double
        if char == ";" and not in_single and not in_double:
            statement = "".join(current).strip()
            if statement:
                statements.append(statement)
            current = []
        else:
            current.append(char)
    tail = "".join(current).strip()
    if tail:
        statements.append(tail)
    return statements
