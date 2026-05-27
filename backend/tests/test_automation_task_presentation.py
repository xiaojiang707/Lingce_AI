# 用途：验证不支持的历史自动化任务不会在页面展示为假成功。
# 命名原因：test_ 前缀便于 pytest 发现，后半部分说明验证自动化任务展示。
from app.routers.automation import _decorate_task


def test_unsupported_automation_task_hides_stale_success_result():
    task = _decorate_task(
        {
            "id": 1,
            "name": "登录链路 UI 回归",
            "target": "selenium-login-suite",
            "status": "执行完成",
            "pass_rate": 100,
            "duration": "0.9s",
            "last_run": "2026-05-24 17:10:34",
            "logs": "[WARN] 原命令不是 pytest，本次使用本机示例冒烟命令替代\n3 passed",
        }
    )

    assert task["command_supported"] is False
    assert task["display_status"] == "不可执行"
    assert task["display_pass_rate"] is None
    assert task["display_duration"] == "-"
    assert "旧执行日志已隐藏" in task["display_logs"]
    assert "3 passed" not in task["display_logs"]
