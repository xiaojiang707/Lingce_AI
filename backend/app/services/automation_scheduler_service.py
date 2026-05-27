# 用途：实现自动化任务运行、调度、重试、取消和结果落库逻辑。
# 命名原因：automation_scheduler_service 表示自动化调度服务，突出 schedule/run/cancel 职责。
from __future__ import annotations

import threading
import time
from datetime import datetime, timedelta
from typing import Any

from fastapi import HTTPException

from app.database.session import dict_from_row, dicts_from_rows, get_connection
from app.services.local_test_runner import cancel_pytest_run, run_pytest_command, validate_local_command


_SCHEDULER_THREAD: threading.Thread | None = None
_STOP_EVENT = threading.Event()
_RUN_LOCK = threading.Lock()


def start_scheduler() -> None:
    global _SCHEDULER_THREAD
    if _SCHEDULER_THREAD and _SCHEDULER_THREAD.is_alive():
        return
    _STOP_EVENT.clear()
    _SCHEDULER_THREAD = threading.Thread(target=_scheduler_loop, name="aitestflow-scheduler", daemon=True)
    _SCHEDULER_THREAD.start()


def list_schedules() -> list[dict[str, Any]]:
    _ensure_default_schedules()
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT s.*, t.name AS task_name, t.target AS target
            FROM automation_schedules s
            JOIN automation_tasks t ON t.id = s.task_id
            ORDER BY s.id DESC
            """
        ).fetchall()
    return [_decorate_schedule(item) for item in dicts_from_rows(rows)]


def _ensure_default_schedules() -> None:
    with get_connection() as conn:
        if conn.execute("SELECT COUNT(*) AS count FROM automation_schedules").fetchone()["count"]:
            return
        task = dict_from_row(conn.execute("SELECT * FROM automation_tasks ORDER BY id LIMIT 1").fetchone())
        if not task:
            return
        conn.execute(
            """
            INSERT INTO automation_schedules
                (task_id, name, mode, interval_minutes, weekday, run_time, enabled, status, retry_limit, retry_delay_minutes, next_run_at, last_status)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (task["id"], "每日核心 API 冒烟", "daily", 1440, None, "09:00", 1, "启用", 1, 5, _next_run_time({"mode": "daily", "run_time": "09:00"}), "未执行"),
        )
        conn.commit()


def create_schedule(payload: dict[str, Any]) -> dict[str, Any]:
    _validate_schedule(payload)
    next_run_at = _next_run_time(payload)
    with get_connection() as conn:
        task = dict_from_row(conn.execute("SELECT * FROM automation_tasks WHERE id = ?", (payload["task_id"],)).fetchone())
        if not task:
            raise HTTPException(status_code=404, detail="Automation task not found")
        validate_local_command(task["target"])
        cursor = conn.execute(
            """
            INSERT INTO automation_schedules
                (task_id, name, mode, interval_minutes, weekday, run_time, enabled, status, retry_limit, retry_delay_minutes, next_run_at, last_status)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                payload["task_id"],
                payload["name"],
                payload.get("mode", "daily"),
                payload.get("interval_minutes", 1440),
                payload.get("weekday"),
                payload.get("run_time", "09:00"),
                1 if payload.get("enabled", True) else 0,
                "启用" if payload.get("enabled", True) else "暂停",
                payload.get("retry_limit", 1),
                payload.get("retry_delay_minutes", 5),
                next_run_at,
                "未执行",
            ),
        )
        conn.commit()
        row = conn.execute("SELECT * FROM automation_schedules WHERE id = ?", (cursor.lastrowid,)).fetchone()
    return _decorate_schedule(dict_from_row(row) or {})


def update_schedule(schedule_id: int, payload: dict[str, Any]) -> dict[str, Any]:
    current = get_schedule(schedule_id)
    updated = {**current, **{key: value for key, value in payload.items() if value is not None}}
    _validate_schedule(updated)
    next_run_at = _next_run_time(updated)
    with get_connection() as conn:
        task = dict_from_row(conn.execute("SELECT * FROM automation_tasks WHERE id = ?", (updated["task_id"],)).fetchone())
        if not task:
            raise HTTPException(status_code=404, detail="Automation task not found")
        validate_local_command(task["target"])
        conn.execute(
            """
            UPDATE automation_schedules
            SET task_id = ?, name = ?, mode = ?, interval_minutes = ?, weekday = ?, run_time = ?, enabled = ?, status = ?, retry_limit = ?, retry_delay_minutes = ?, next_run_at = ?
            WHERE id = ?
            """,
            (
                updated["task_id"],
                updated["name"],
                updated.get("mode", "daily"),
                updated.get("interval_minutes", 1440),
                updated.get("weekday"),
                updated.get("run_time", "09:00"),
                1 if updated.get("enabled", True) else 0,
                "启用" if updated.get("enabled", True) else "暂停",
                updated.get("retry_limit", 1),
                updated.get("retry_delay_minutes", 5),
                next_run_at,
                schedule_id,
            ),
        )
        conn.commit()
    return get_schedule(schedule_id)


def get_schedule(schedule_id: int) -> dict[str, Any]:
    with get_connection() as conn:
        row = conn.execute("SELECT * FROM automation_schedules WHERE id = ?", (schedule_id,)).fetchone()
    item = dict_from_row(row)
    if not item:
        raise HTTPException(status_code=404, detail="Schedule not found")
    return _decorate_schedule(item)


def delete_schedule(schedule_id: int) -> dict[str, Any]:
    with get_connection() as conn:
        conn.execute("DELETE FROM automation_schedules WHERE id = ?", (schedule_id,))
        conn.commit()
    return {"deleted": True, "id": schedule_id}


def pause_schedule(schedule_id: int) -> dict[str, Any]:
    with get_connection() as conn:
        conn.execute("UPDATE automation_schedules SET enabled = 0, status = '暂停' WHERE id = ?", (schedule_id,))
        conn.commit()
    return get_schedule(schedule_id)


def resume_schedule(schedule_id: int) -> dict[str, Any]:
    schedule = get_schedule(schedule_id)
    next_run_at = _next_run_time(schedule)
    with get_connection() as conn:
        conn.execute("UPDATE automation_schedules SET enabled = 1, status = '启用', next_run_at = ? WHERE id = ?", (next_run_at, schedule_id))
        conn.commit()
    return get_schedule(schedule_id)


def run_schedule_now(schedule_id: int) -> dict[str, Any]:
    schedule = get_schedule(schedule_id)
    return _execute_schedule(schedule, manual=True)


def list_schedule_runs() -> list[dict[str, Any]]:
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT sr.*, s.name AS schedule_name, t.name AS task_name
            FROM automation_schedule_runs sr
            LEFT JOIN automation_schedules s ON s.id = sr.schedule_id
            LEFT JOIN automation_tasks t ON t.id = sr.task_id
            ORDER BY sr.id DESC
            """
        ).fetchall()
    return dicts_from_rows(rows)


def run_task_once(task_id: int) -> dict[str, Any]:
    with get_connection() as conn:
        row = conn.execute("SELECT * FROM automation_tasks WHERE id = ?", (task_id,)).fetchone()
        task = dict_from_row(row)
        if not task:
            raise HTTPException(status_code=404, detail="Automation task not found")
        validate_local_command(task["target"])
        run_cursor = conn.execute(
            "INSERT INTO automation_runs (task_id, task_name, status, pass_rate, duration, logs) VALUES (?, ?, ?, ?, ?, ?)",
            (task_id, task["name"], "运行中", 0, "-", "任务已启动，等待 pytest 返回结果。"),
        )
        conn.commit()
        run_id = run_cursor.lastrowid

    run_result = run_pytest_command(task["target"], fallback_to_sample=True, run_id=run_id)
    status = _status_label(run_result["status"])
    logs = "\n".join(part for part in [task.get("logs", ""), "", run_result["log"]] if part)
    result = {**task, "status": status, "pass_rate": run_result["pass_rate"], "duration": run_result["duration"], "logs": logs, "run_id": run_id}
    _persist_run_result(task, run_id, result)
    return result


def cancel_run(run_id: int) -> dict[str, Any]:
    canceled_process = cancel_pytest_run(run_id)
    with get_connection() as conn:
        row = conn.execute("SELECT * FROM automation_runs WHERE id = ?", (run_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Automation run not found")
        run = dict_from_row(row) or {}
        if run.get("status") == "运行中":
            logs = "\n".join(part for part in [run.get("logs", ""), "[CANCEL] 用户取消了本次执行。"] if part)
            conn.execute("UPDATE automation_runs SET status = ?, logs = ? WHERE id = ?", ("已取消", logs, run_id))
            conn.execute("UPDATE automation_tasks SET status = ?, logs = ? WHERE id = ?", ("已取消", logs, run["task_id"]))
        conn.commit()
    return {"id": run_id, "canceled": True, "process_terminated": canceled_process}


def _scheduler_loop() -> None:
    while not _STOP_EVENT.is_set():
        try:
            _run_due_schedules()
        except Exception:
            pass
        _STOP_EVENT.wait(30)


def _run_due_schedules() -> None:
    now = _dt()
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT * FROM automation_schedules WHERE enabled = 1 AND next_run_at IS NOT NULL AND next_run_at <= ?",
            (_format_dt(now),),
        ).fetchall()
    for row in dicts_from_rows(rows):
        _execute_schedule(row, manual=False)


def _execute_schedule(schedule: dict[str, Any], manual: bool) -> dict[str, Any]:
    with _RUN_LOCK:
        with get_connection() as conn:
            task = dict_from_row(conn.execute("SELECT * FROM automation_tasks WHERE id = ?", (schedule["task_id"],)).fetchone())
            if not task:
                raise HTTPException(status_code=404, detail="Automation task not found")
            validate_local_command(task["target"])
            run_cursor = conn.execute(
                "INSERT INTO automation_runs (task_id, task_name, status, pass_rate, duration, logs) VALUES (?, ?, ?, ?, ?, ?)",
                (task["id"], task["name"], "运行中", 0, "-", "调度任务已启动。"),
            )
            schedule_cursor = conn.execute(
                "INSERT INTO automation_schedule_runs (schedule_id, task_id, automation_run_id, status, attempt, log) VALUES (?, ?, ?, ?, ?, ?)",
                (schedule["id"], task["id"], run_cursor.lastrowid, "运行中", int(schedule.get("retry_count") or 0) + 1, "调度任务已启动。"),
            )
            conn.commit()
            automation_run_id = run_cursor.lastrowid
            schedule_run_id = schedule_cursor.lastrowid

        run_result = run_pytest_command(task["target"], fallback_to_sample=True, run_id=automation_run_id)
        status = _status_label(run_result["status"])
        logs = "\n".join(part for part in [task.get("logs", ""), "", run_result["log"]] if part)
        result = {**task, "status": status, "pass_rate": run_result["pass_rate"], "duration": run_result["duration"], "logs": logs, "run_id": automation_run_id}
        _persist_run_result(task, automation_run_id, result)

        failed = run_result["status"] == "failed"
        retry_count = int(schedule.get("retry_count") or 0)
        retry_limit = int(schedule.get("retry_limit") or 1)
        retry_delay = int(schedule.get("retry_delay_minutes") or 5)
        if failed and retry_count < retry_limit:
            next_run_at = _format_dt(_dt() + timedelta(minutes=retry_delay))
            next_retry_count = retry_count + 1
        else:
            next_run_at = _next_run_time(schedule, from_time=_dt())
            next_retry_count = 0

        with get_connection() as conn:
            conn.execute(
                "UPDATE automation_schedule_runs SET status = ?, log = ?, finished_at = CURRENT_TIMESTAMP WHERE id = ?",
                (status, logs, schedule_run_id),
            )
            conn.execute(
                """
                UPDATE automation_schedules
                SET last_run_at = CURRENT_TIMESTAMP, last_status = ?, retry_count = ?, next_run_at = ?, status = ?
                WHERE id = ?
                """,
                (status, next_retry_count, next_run_at, "启用", schedule["id"]),
            )
            conn.commit()
        return result


def _persist_run_result(task: dict[str, Any], run_id: int, result: dict[str, Any]) -> None:
    with get_connection() as conn:
        conn.execute(
            "UPDATE automation_runs SET status = ?, pass_rate = ?, duration = ?, logs = ? WHERE id = ?",
            (result["status"], result["pass_rate"], result["duration"], result["logs"], run_id),
        )
        conn.execute(
            "UPDATE automation_tasks SET status = ?, pass_rate = ?, duration = ?, logs = ?, last_run = CURRENT_TIMESTAMP WHERE id = ?",
            (result["status"], result["pass_rate"], result["duration"], result["logs"], task["id"]),
        )
        conn.execute(
            "INSERT INTO notifications (title, content, tone, read) VALUES (?, ?, ?, 0)",
            ("自动化任务执行完成", f"{task['name']} 执行结果：{result['status']}，通过率 {result['pass_rate']}%。", "green" if result["pass_rate"] >= 90 else "red"),
        )
        conn.commit()


def _validate_schedule(payload: dict[str, Any]) -> None:
    mode = payload.get("mode", "daily")
    if mode not in {"manual", "daily", "weekly", "interval"}:
        raise HTTPException(status_code=400, detail="Unsupported schedule mode")
    if int(payload.get("interval_minutes") or 0) <= 0:
        raise HTTPException(status_code=400, detail="interval_minutes must be greater than 0")
    if mode == "weekly" and payload.get("weekday") is not None and int(payload["weekday"]) not in range(7):
        raise HTTPException(status_code=400, detail="weekday must be 0-6")


def _next_run_time(schedule: dict[str, Any], from_time: datetime | None = None) -> str | None:
    mode = schedule.get("mode", "daily")
    if mode == "manual":
        return None
    now = from_time or _dt()
    if mode == "interval":
        return _format_dt(now + timedelta(minutes=int(schedule.get("interval_minutes") or 60)))
    hour, minute = _parse_run_time(schedule.get("run_time") or "09:00")
    candidate = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
    if mode == "daily":
        if candidate <= now:
            candidate += timedelta(days=1)
        return _format_dt(candidate)
    weekday = int(schedule.get("weekday") if schedule.get("weekday") is not None else now.weekday())
    days = (weekday - now.weekday()) % 7
    candidate += timedelta(days=days)
    if candidate <= now:
        candidate += timedelta(days=7)
    return _format_dt(candidate)


def _parse_run_time(value: str) -> tuple[int, int]:
    try:
        hour, minute = value.split(":", 1)
        return int(hour), int(minute)
    except (ValueError, AttributeError) as exc:
        raise HTTPException(status_code=400, detail="run_time must use HH:MM") from exc


def _status_label(status: str) -> str:
    return {"passed": "执行完成", "failed": "执行失败", "canceled": "已取消"}.get(status, status)


def _decorate_schedule(item: dict[str, Any]) -> dict[str, Any]:
    item["enabled"] = bool(item.get("enabled"))
    item["cron"] = _human_schedule(item)
    item["target"] = item.get("target") or item.get("task_name") or ""
    return item


def _human_schedule(item: dict[str, Any]) -> str:
    mode = item.get("mode")
    if mode == "manual":
        return "手动执行"
    if mode == "interval":
        return f"每 {item.get('interval_minutes')} 分钟"
    if mode == "weekly":
        weekdays = ["周一", "周二", "周三", "周四", "周五", "周六", "周日"]
        weekday = int(item.get("weekday") or 0)
        return f"每{weekdays[weekday]} {item.get('run_time')}"
    return f"每日 {item.get('run_time')}"


def _dt() -> datetime:
    return datetime.now().replace(microsecond=0)


def _format_dt(value: datetime) -> str:
    return value.strftime("%Y-%m-%d %H:%M:%S")
