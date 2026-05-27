# 用途：提供本机自动化任务、执行记录和调度任务接口。
# 命名原因：automation 表示自动化测试模块，和页面业务名称一致。
from fastapi import APIRouter, Depends

from app.database.session import dict_from_row, dicts_from_rows, get_connection
from app.schemas.product_ops import AutomationScheduleCreate, AutomationScheduleUpdate, AutomationTaskCreate
from app.services import automation_scheduler_service
from app.services.auth_service import require_demo_token
from app.services.local_test_runner import validate_local_command


router = APIRouter(dependencies=[Depends(require_demo_token)])


@router.get("/tasks")
def list_tasks() -> list[dict]:
    with get_connection() as conn:
        rows = conn.execute("SELECT * FROM automation_tasks ORDER BY id DESC").fetchall()
        return [_decorate_task(item) for item in dicts_from_rows(rows)]


@router.post("/tasks")
def create_task(payload: AutomationTaskCreate) -> dict:
    validate_local_command(payload.target)
    with get_connection() as conn:
        cursor = conn.execute(
            "INSERT INTO automation_tasks (name, target, status, pass_rate, duration, last_run, logs) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (
                payload.name,
                payload.target,
                payload.status,
                payload.pass_rate,
                payload.duration,
                payload.last_run,
                payload.logs,
            ),
        )
        conn.commit()
        row = conn.execute("SELECT * FROM automation_tasks WHERE id = ?", (cursor.lastrowid,)).fetchone()
        return _decorate_task(dict_from_row(row) or {})


@router.post("/tasks/{task_id}/run")
def run_task(task_id: int) -> dict:
    return automation_scheduler_service.run_task_once(task_id)


@router.get("/runs")
def list_runs() -> list[dict]:
    with get_connection() as conn:
        rows = conn.execute("SELECT * FROM automation_runs ORDER BY id DESC").fetchall()
        return dicts_from_rows(rows)


@router.post("/runs/{run_id}/cancel")
def cancel_run(run_id: int) -> dict:
    return automation_scheduler_service.cancel_run(run_id)


@router.get("/schedules")
def list_schedules() -> list[dict]:
    return automation_scheduler_service.list_schedules()


@router.post("/schedules")
def create_schedule(payload: AutomationScheduleCreate) -> dict:
    return automation_scheduler_service.create_schedule(payload.model_dump())


@router.put("/schedules/{schedule_id}")
def update_schedule(schedule_id: int, payload: AutomationScheduleUpdate) -> dict:
    return automation_scheduler_service.update_schedule(schedule_id, payload.model_dump(exclude_unset=True))


@router.delete("/schedules/{schedule_id}")
def delete_schedule(schedule_id: int) -> dict:
    return automation_scheduler_service.delete_schedule(schedule_id)


@router.post("/schedules/{schedule_id}/pause")
def pause_schedule(schedule_id: int) -> dict:
    return automation_scheduler_service.pause_schedule(schedule_id)


@router.post("/schedules/{schedule_id}/resume")
def resume_schedule(schedule_id: int) -> dict:
    return automation_scheduler_service.resume_schedule(schedule_id)


@router.post("/schedules/{schedule_id}/run-now")
def run_schedule_now(schedule_id: int) -> dict:
    return automation_scheduler_service.run_schedule_now(schedule_id)


@router.get("/schedule-runs")
def list_schedule_runs() -> list[dict]:
    return automation_scheduler_service.list_schedule_runs()


def _decorate_task(item: dict) -> dict:
    try:
        item["command_kind"] = validate_local_command(item.get("target", ""))
        item["command_supported"] = True
        item["command_warning"] = ""
        item["display_status"] = item.get("status")
        item["display_pass_rate"] = item.get("pass_rate")
        item["display_duration"] = item.get("duration")
        item["display_last_run"] = item.get("last_run")
        item["display_logs"] = item.get("logs")
    except Exception as exc:
        item["command_kind"] = "unsupported"
        item["command_supported"] = False
        item["command_warning"] = getattr(exc, "detail", "Unsupported automation command")
        item["display_status"] = "不可执行"
        item["display_pass_rate"] = None
        item["display_duration"] = "-"
        item["display_last_run"] = "历史记录"
        item["display_logs"] = "\n".join(
            [
                "[BLOCKED] 这个历史任务命令不在当前白名单内，不能作为真实自动化结果展示。",
                f"[ORIGINAL_COMMAND] {item.get('target', '')}",
                f"[REASON] {item['command_warning']}",
                "[INFO] 旧执行日志已隐藏，请新建 pytest / npm test 任务，或用 pytest 承载 Selenium/Appium 套件。",
            ]
        )
    return item
