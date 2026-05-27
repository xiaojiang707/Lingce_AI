# 用途：实现组织、团队、成员、角色和项目权限逻辑。
# 命名原因：org_service 表示组织管理模块的业务服务。
from fastapi import HTTPException

from app.database.session import dict_from_row, dicts_from_rows, get_connection
from app.services.auth_service import hash_password


DEFAULT_ROLES = [
    ("owner", "Owner", "拥有本机平台全部权限"),
    ("qa_lead", "测试负责人", "管理测试计划、用例、Bug 和报告"),
    ("tester", "测试工程师", "维护需求、用例、Bug 和执行记录"),
    ("developer", "开发负责人", "查看项目并处理 Bug"),
    ("viewer", "只读访客", "只读查看项目和报告"),
]

ROLE_PERMISSIONS = {
    "owner": ["org:admin", "member:write", "project:read", "project:write", "test:write", "bug:write", "automation:run", "report:read", "report:export", "integration:admin"],
    "qa_lead": ["project:read", "project:write", "test:write", "bug:write", "automation:run", "report:read", "report:export"],
    "tester": ["project:read", "test:write", "bug:write", "automation:run", "report:read"],
    "developer": ["project:read", "bug:write", "ci:read", "log:analyze", "report:read"],
    "viewer": ["project:read", "report:read"],
}


def ensure_org_seed() -> None:
    with get_connection() as conn:
        if conn.execute("SELECT COUNT(*) AS count FROM organizations").fetchone()["count"] == 0:
            conn.execute("INSERT INTO organizations (name, domain, plan) VALUES (?, ?, ?)", ("灵测AI Local", "local", "Personal"))
        org_id = conn.execute("SELECT id FROM organizations ORDER BY id LIMIT 1").fetchone()["id"]

        if conn.execute("SELECT COUNT(*) AS count FROM teams").fetchone()["count"] == 0:
            conn.executemany(
                "INSERT INTO teams (organization_id, name, description) VALUES (?, ?, ?)",
                [
                    (org_id, "个人测试工作台", "本机个人使用的默认团队。"),
                    (org_id, "质量效率", "负责需求、用例、Bug、自动化和报告。"),
                    (org_id, "研发协作", "负责开发联调、回归修复和发布准入。"),
                ],
            )

        for key, name, description in DEFAULT_ROLES:
            existing = conn.execute("SELECT id FROM roles WHERE key = ?", (key,)).fetchone()
            permissions = ",".join(ROLE_PERMISSIONS[key])
            if existing:
                conn.execute("UPDATE roles SET name = ?, description = ?, permissions = ? WHERE id = ?", (name, description, permissions, existing["id"]))
            else:
                conn.execute("INSERT INTO roles (key, name, description, permissions) VALUES (?, ?, ?, ?)", (key, name, description, permissions))

        demo_user = conn.execute("SELECT id FROM users WHERE email = ?", ("demo@aitestflow.local",)).fetchone()
        team_id = conn.execute("SELECT id FROM teams ORDER BY id LIMIT 1").fetchone()["id"]
        if demo_user and conn.execute("SELECT COUNT(*) AS count FROM organization_members WHERE user_id = ?", (demo_user["id"],)).fetchone()["count"] == 0:
            conn.execute(
                "INSERT INTO organization_members (organization_id, user_id, team_id, role_key, status) VALUES (?, ?, ?, ?, ?)",
                (org_id, demo_user["id"], team_id, "owner", "active"),
            )
        conn.commit()


def overview() -> dict:
    ensure_org_seed()
    with get_connection() as conn:
        organization = dict_from_row(conn.execute("SELECT * FROM organizations ORDER BY id LIMIT 1").fetchone())
        teams = dicts_from_rows(conn.execute("SELECT * FROM teams ORDER BY id").fetchall())
        roles = dicts_from_rows(conn.execute("SELECT * FROM roles ORDER BY id").fetchall())
        members = dicts_from_rows(
            conn.execute(
                """
                SELECT om.id, om.organization_id, om.user_id, om.team_id, om.role_key, om.status, om.created_at,
                       users.name, users.email, users.role, users.auth_provider, users.last_login_at,
                       teams.name AS team_name, roles.name AS role_name
                FROM organization_members om
                JOIN users ON users.id = om.user_id
                LEFT JOIN teams ON teams.id = om.team_id
                LEFT JOIN roles ON roles.key = om.role_key
                ORDER BY om.id DESC
                """
            ).fetchall()
        )
        project_members = dicts_from_rows(
            conn.execute(
                """
                SELECT pm.id, pm.project_id, pm.user_id, pm.project_role,
                       projects.name AS project_name, users.name AS user_name
                FROM project_members pm
                JOIN projects ON projects.id = pm.project_id
                JOIN users ON users.id = pm.user_id
                ORDER BY pm.id DESC
                """
            ).fetchall()
        )
    return {"organization": organization, "teams": teams, "roles": roles, "members": members, "projectMembers": project_members}


def invite_member(payload: dict) -> dict:
    ensure_org_seed()
    _assert_valid_role(payload["role_key"])
    with get_connection() as conn:
        org_id = conn.execute("SELECT id FROM organizations ORDER BY id LIMIT 1").fetchone()["id"]
        team = conn.execute("SELECT id FROM teams WHERE id = ?", (payload["team_id"],)).fetchone()
        if not team:
            raise HTTPException(status_code=404, detail="Team not found")
        existing = conn.execute("SELECT * FROM users WHERE email = ?", (payload["email"],)).fetchone()
        if existing:
            user_id = existing["id"]
            conn.execute("UPDATE users SET name = ? WHERE id = ?", (payload["name"], user_id))
        else:
            cursor = conn.execute(
                "INSERT INTO users (name, email, role, password_hash, auth_provider, is_active) VALUES (?, ?, ?, ?, ?, 1)",
                (payload["name"], payload["email"], "Enterprise Member", hash_password("ChangeMe123"), "password"),
            )
            user_id = cursor.lastrowid
        current_member = conn.execute("SELECT id FROM organization_members WHERE user_id = ? ORDER BY id LIMIT 1", (user_id,)).fetchone()
        if current_member:
            conn.execute(
                "UPDATE organization_members SET organization_id = ?, team_id = ?, role_key = ?, status = 'invited' WHERE id = ?",
                (org_id, payload["team_id"], payload["role_key"], current_member["id"]),
            )
            member_id = current_member["id"]
        else:
            cursor = conn.execute(
                "INSERT INTO organization_members (organization_id, user_id, team_id, role_key, status) VALUES (?, ?, ?, ?, ?)",
                (org_id, user_id, payload["team_id"], payload["role_key"], "invited"),
            )
            member_id = cursor.lastrowid
        conn.commit()
        return _member_by_id(conn, member_id)


def update_member_role(member_id: int, role_key: str) -> dict:
    _assert_valid_role(role_key)
    with get_connection() as conn:
        member = conn.execute("SELECT id FROM organization_members WHERE id = ?", (member_id,)).fetchone()
        if not member:
            raise HTTPException(status_code=404, detail="Member not found")
        conn.execute("UPDATE organization_members SET role_key = ? WHERE id = ?", (role_key, member_id))
        conn.commit()
        return _member_by_id(conn, member_id)


def update_member_status(member_id: int, status: str) -> dict:
    if status not in {"active", "invited", "disabled"}:
        raise HTTPException(status_code=400, detail="Status must be active, invited, or disabled")
    with get_connection() as conn:
        member = conn.execute("SELECT user_id FROM organization_members WHERE id = ?", (member_id,)).fetchone()
        if not member:
            raise HTTPException(status_code=404, detail="Member not found")
        conn.execute("UPDATE organization_members SET status = ? WHERE id = ?", (status, member_id))
        conn.execute("UPDATE users SET is_active = ? WHERE id = ?", (0 if status == "disabled" else 1, member["user_id"]))
        conn.commit()
        return _member_by_id(conn, member_id)


def assign_project_member(payload: dict) -> dict:
    with get_connection() as conn:
        project = conn.execute("SELECT id FROM projects WHERE id = ?", (payload["project_id"],)).fetchone()
        user = conn.execute("SELECT id FROM users WHERE id = ?", (payload["user_id"],)).fetchone()
        if not project or not user:
            raise HTTPException(status_code=404, detail="Project or user not found")
        cursor = conn.execute(
            "INSERT INTO project_members (project_id, user_id, project_role) VALUES (?, ?, ?)",
            (payload["project_id"], payload["user_id"], payload["project_role"]),
        )
        conn.commit()
        row = conn.execute("SELECT * FROM project_members WHERE id = ?", (cursor.lastrowid,)).fetchone()
        return dict_from_row(row)


def my_permissions(user: dict) -> dict:
    ensure_org_seed()
    with get_connection() as conn:
        member = dict_from_row(conn.execute("SELECT * FROM organization_members WHERE user_id = ? AND status = 'active' ORDER BY id LIMIT 1", (user["id"],)).fetchone())
        role_key = member["role_key"] if member else "viewer"
        role = dict_from_row(conn.execute("SELECT * FROM roles WHERE key = ?", (role_key,)).fetchone())
    permissions = role["permissions"].split(",") if role and role.get("permissions") else ROLE_PERMISSIONS.get(role_key, ROLE_PERMISSIONS["viewer"])
    return {"role_key": role_key, "permissions": permissions}


def _member_by_id(conn, member_id: int) -> dict:
    row = conn.execute(
        """
        SELECT om.*, users.name, users.email, users.auth_provider, users.last_login_at,
               teams.name AS team_name, roles.name AS role_name
        FROM organization_members om
        JOIN users ON users.id = om.user_id
        LEFT JOIN teams ON teams.id = om.team_id
        LEFT JOIN roles ON roles.key = om.role_key
        WHERE om.id = ?
        """,
        (member_id,),
    ).fetchone()
    return dict_from_row(row)


def _assert_valid_role(role_key: str) -> None:
    if role_key not in ROLE_PERMISSIONS:
        raise HTTPException(status_code=400, detail="Unknown role")
