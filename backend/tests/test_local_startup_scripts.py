# 用途：验证本地启动和状态脚本的关键内容。
# 命名原因：test_ 前缀便于 pytest 发现，local_startup_scripts 表示本地启动脚本测试。
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


def test_doctor_script_exists_and_checks_startup_prerequisites():
    doctor = ROOT / "scripts" / "doctor-local.ps1"
    assert doctor.exists(), "scripts/doctor-local.ps1 should provide a one-command startup preflight check"
    text = doctor.read_text(encoding="utf-8")
    for expected in [
        "backend\\requirements.txt",
        "frontend\\node_modules\\.bin\\vite.cmd",
        "Test-PythonPackage",
        "fastapi",
        "uvicorn",
        "pymysql",
        "DB_BACKEND",
        "Get-NetTCPConnection",
    ]:
        assert expected in text


def test_start_script_runs_doctor_and_captures_logs():
    start = ROOT / "scripts" / "start-local.ps1"
    text = start.read_text(encoding="utf-8")
    assert "doctor-local.ps1" in text
    assert "backend.log" in text
    assert "frontend.log" in text
    assert "RedirectStandardOutput" in text
    assert "RedirectStandardError" in text
    assert "StatusCode -lt 400" in text


def test_status_script_uses_project_root_and_reports_runtime_logs():
    status = ROOT / "scripts" / "status-local.ps1"
    text = status.read_text(encoding="utf-8")
    assert "doctor-local.ps1" in text
    assert "aitestflow-pids.json" in text
    assert "backend.log" in text
    assert "frontend.log" in text
