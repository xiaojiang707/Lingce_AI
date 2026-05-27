# 用途：验证本机自动化命令白名单、pytest/npm 执行和 Selenium/Appium 规则。
# 命名原因：test_ 前缀便于 pytest 发现，local_test_runner 对应本机测试执行器。
import subprocess
import sys
from types import SimpleNamespace

import pytest

try:
    from fastapi import HTTPException
except ModuleNotFoundError:
    class HTTPException(Exception):
        def __init__(self, status_code: int, detail: str):
            super().__init__(detail)
            self.status_code = status_code
            self.detail = detail

    sys.modules["fastapi"] = SimpleNamespace(HTTPException=HTTPException)

from app.services import local_test_runner


class FakeProcess:
    returncode = 0

    def __init__(self, args, **kwargs):
        self.args = args
        self.kwargs = kwargs

    def communicate(self, timeout=None):
        return "npm test passed", ""


def test_rejects_unsupported_local_command_instead_of_running_sample_pytest():
    with pytest.raises(HTTPException) as exc_info:
        local_test_runner.run_pytest_command("python run_selenium.py", fallback_to_sample=True)

    assert exc_info.value.status_code == 400
    assert "Unsupported automation command" in exc_info.value.detail
    assert "pytest" in exc_info.value.detail
    assert "npm" in exc_info.value.detail


def test_accepts_pytest_backed_selenium_and_appium_suite_commands():
    assert local_test_runner.validate_suite_command("selenium", "python -m pytest local_tests/ui -q") == "pytest"
    assert local_test_runner.validate_suite_command("appium", "pytest local_tests/mobile -q") == "pytest"


def test_rejects_non_pytest_selenium_and_appium_suite_commands():
    with pytest.raises(HTTPException) as selenium_error:
        local_test_runner.validate_suite_command("selenium", "npm test")

    with pytest.raises(HTTPException) as appium_error:
        local_test_runner.validate_suite_command("appium", "python run_appium.py")

    assert selenium_error.value.status_code == 400
    assert "Selenium/Appium suites must use pytest" in selenium_error.value.detail
    assert appium_error.value.status_code == 400
    assert "Selenium/Appium suites must use pytest" in appium_error.value.detail


def test_runs_allowlisted_npm_test_command(monkeypatch, tmp_path):
    captured = {}

    def fake_popen(args, **kwargs):
        captured["args"] = args
        captured["kwargs"] = kwargs
        return FakeProcess(args, **kwargs)

    monkeypatch.setenv("AITESTFLOW_NPM_WORKDIR", str(tmp_path))
    monkeypatch.setattr(subprocess, "Popen", fake_popen)

    result = local_test_runner.run_pytest_command("npm.cmd test")

    assert captured["args"] == ["npm.cmd", "test"]
    assert result["status"] == "passed"
    assert result["command"] == "npm.cmd test"
    assert result["requested_command"] == "npm.cmd test"
    assert result["results"][0]["case_title"] == "npm command"
    assert "[RUN] npm.cmd test" in result["log"]
