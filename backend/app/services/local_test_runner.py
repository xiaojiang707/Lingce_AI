# 用途：负责校验并真实执行本机 pytest/npm 自动化命令，解析测试结果。
# 命名原因：local_test_runner 表示本机测试命令执行器，runner 强调运行命令。
from __future__ import annotations

import os
import shlex
import subprocess
import threading
import time
import uuid
from pathlib import Path
from xml.etree import ElementTree

from fastapi import HTTPException


BACKEND_DIR = Path(__file__).resolve().parents[2]
PROJECT_DIR = BACKEND_DIR.parent
FRONTEND_DIR = PROJECT_DIR / "frontend"
DEFAULT_TIMEOUT_SECONDS = 120
SUPPORTED_COMMANDS = "pytest, python -m pytest, py -m pytest, npm test, npm run test"
PYTEST_BACKED_FRAMEWORKS = {"selenium", "appium"}
_ACTIVE_PROCESSES: dict[int, subprocess.Popen] = {}
_CANCELED_RUNS: set[int] = set()
_PROCESS_LOCK = threading.Lock()


def validate_local_command(command: str | None) -> str:
    command_kind = _command_kind((command or "").strip())
    if not command_kind:
        raise HTTPException(status_code=400, detail=f"Unsupported automation command. Supported commands: {SUPPORTED_COMMANDS}")
    return command_kind


def validate_suite_command(framework: str | None, command: str | None) -> str:
    normalized_framework = (framework or "").strip().lower()
    if normalized_framework in PYTEST_BACKED_FRAMEWORKS:
        command_kind = _command_kind((command or "").strip())
        if command_kind != "pytest":
            raise HTTPException(status_code=400, detail="Selenium/Appium suites must use pytest commands so JUnit results can be parsed and stored.")
        return command_kind
    return validate_local_command(command)


def run_pytest_command(command: str | None, *, fallback_to_sample: bool = True, run_id: int | None = None) -> dict:
    requested_command = (command or "").strip()
    command_to_run = requested_command
    command_kind = validate_local_command(command_to_run)

    workdir = _resolve_workdir(command_kind)
    if not workdir.exists():
        raise HTTPException(status_code=400, detail=f"Test workdir does not exist: {workdir}")

    timeout = _int_env("AITESTFLOW_TEST_TIMEOUT_SECONDS", DEFAULT_TIMEOUT_SECONDS)
    runtime_dir = workdir / ".runtime" / "command-results"
    runtime_dir.mkdir(parents=True, exist_ok=True)
    junit_path = runtime_dir / f"pytest-{uuid.uuid4().hex}.xml"

    args = _split_command(command_to_run)
    if command_kind == "pytest":
        args = _append_junitxml(args, junit_path)

    started = time.perf_counter()
    process = None
    try:
        process = subprocess.Popen(
            args,
            cwd=str(workdir),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        if run_id is not None:
            with _PROCESS_LOCK:
                _ACTIVE_PROCESSES[run_id] = process
        stdout, stderr = process.communicate(timeout=timeout)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=400, detail=f"Command not found: {args[0]}") from exc
    except subprocess.TimeoutExpired as exc:
        if process:
            process.kill()
            stdout, stderr = process.communicate()
        duration = time.perf_counter() - started
        return _timeout_result(command_to_run, timeout, duration, exc)
    finally:
        if run_id is not None:
            with _PROCESS_LOCK:
                _ACTIVE_PROCESSES.pop(run_id, None)

    duration = time.perf_counter() - started
    parsed = _parse_junit(junit_path) if command_kind == "pytest" else _synthetic_command_result(command_kind, process.returncode, duration, stdout, stderr)
    canceled = run_id in _CANCELED_RUNS if run_id is not None else False
    if canceled and run_id is not None:
        _CANCELED_RUNS.discard(run_id)
    status = "canceled" if canceled else ("passed" if process.returncode == 0 and parsed["failed_cases"] == 0 else "failed")
    total_cases = parsed["total_cases"]
    passed_cases = parsed["passed_cases"]
    failed_cases = parsed["failed_cases"]
    pass_rate = int((passed_cases / total_cases) * 100) if total_cases else (100 if process.returncode == 0 else 0)
    results = parsed["results"] or [
        {
            "case_title": f"{command_kind} command",
            "status": status,
            "duration": _format_seconds(duration),
            "error_message": "" if status == "passed" else f"{command_kind} command failed before collecting detailed cases",
        }
    ]
    log_parts = [
        f"[RUN] {' '.join(args)}",
        f"[CWD] {workdir}",
        f"[EXIT] {process.returncode}",
        "",
        stdout.strip(),
        stderr.strip(),
    ]
    return {
        "status": status,
        "pass_rate": pass_rate,
        "total_cases": total_cases or len(results),
        "passed_cases": passed_cases if total_cases else sum(1 for item in results if item["status"] == "passed"),
        "failed_cases": failed_cases if total_cases else sum(1 for item in results if item["status"] == "failed"),
        "duration": _format_seconds(duration),
        "log": "\n".join(part for part in log_parts if part).strip(),
        "results": results,
        "command": command_to_run,
        "requested_command": requested_command,
        "command_kind": command_kind,
    }


def cancel_pytest_run(run_id: int) -> bool:
    with _PROCESS_LOCK:
        process = _ACTIVE_PROCESSES.get(run_id)
        if not process:
            return False
        _CANCELED_RUNS.add(run_id)
        process.terminate()
        return True


def _command_kind(command: str) -> str:
    if not command:
        return ""
    args = _split_command(command)
    if not args:
        return ""
    first = args[0].lower()
    if first in {"pytest", "pytest.exe"}:
        return "pytest"
    if len(args) >= 3 and first in {"python", "python.exe", "py", "py.exe"} and args[1] == "-m" and args[2] == "pytest":
        return "pytest"
    if first in {"npm", "npm.cmd", "npm.exe"} and len(args) == 2 and args[1] == "test":
        return "npm"
    if first in {"npm", "npm.cmd", "npm.exe"} and len(args) == 3 and args[1] == "run" and args[2] == "test":
        return "npm"
    return ""


def _split_command(command: str) -> list[str]:
    try:
        return shlex.split(command, posix=False)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=f"Invalid command: {exc}") from exc


def _resolve_workdir(command_kind: str) -> Path:
    if command_kind == "npm":
        raw_workdir = os.getenv("AITESTFLOW_NPM_WORKDIR", str(FRONTEND_DIR))
        base_dir = PROJECT_DIR
    else:
        raw_workdir = os.getenv("AITESTFLOW_TEST_WORKDIR", str(BACKEND_DIR))
        base_dir = BACKEND_DIR
    workdir = Path(raw_workdir)
    if not workdir.is_absolute():
        workdir = base_dir / workdir
    return workdir.resolve()


def _append_junitxml(args: list[str], junit_path: Path) -> list[str]:
    if any(arg.startswith("--junitxml") for arg in args):
        return args
    return [*args, f"--junitxml={junit_path}"]


def _parse_junit(junit_path: Path) -> dict:
    if not junit_path.exists():
        return {"total_cases": 0, "passed_cases": 0, "failed_cases": 0, "results": []}
    root = ElementTree.parse(junit_path).getroot()
    suites = [root] if root.tag == "testsuite" else list(root.findall("testsuite"))
    total = sum(int(float(suite.attrib.get("tests", 0))) for suite in suites)
    failures = sum(int(float(suite.attrib.get("failures", 0))) for suite in suites)
    errors = sum(int(float(suite.attrib.get("errors", 0))) for suite in suites)
    skipped = sum(int(float(suite.attrib.get("skipped", 0))) for suite in suites)
    failed = failures + errors
    passed = max(total - failed - skipped, 0)
    results = []
    for testcase in root.iter("testcase"):
        title = ".".join(part for part in [testcase.attrib.get("classname"), testcase.attrib.get("name")] if part)
        duration = _format_seconds(float(testcase.attrib.get("time", 0) or 0))
        failure = testcase.find("failure")
        error = testcase.find("error")
        skip = testcase.find("skipped")
        if failure is not None or error is not None:
            node = failure if failure is not None else error
            results.append({"case_title": title, "status": "failed", "duration": duration, "error_message": (node.text or node.attrib.get("message", "") or "").strip()})
        elif skip is not None:
            results.append({"case_title": title, "status": "skipped", "duration": duration, "error_message": skip.attrib.get("message", "skipped")})
        else:
            results.append({"case_title": title, "status": "passed", "duration": duration, "error_message": ""})
    return {"total_cases": total, "passed_cases": passed, "failed_cases": failed, "results": results}


def _synthetic_command_result(command_kind: str, returncode: int, duration: float, stdout: str, stderr: str) -> dict:
    status = "passed" if returncode == 0 else "failed"
    return {
        "total_cases": 1,
        "passed_cases": 1 if status == "passed" else 0,
        "failed_cases": 0 if status == "passed" else 1,
        "results": [
            {
                "case_title": f"{command_kind} command",
                "status": status,
                "duration": _format_seconds(duration),
                "error_message": "" if status == "passed" else (stderr.strip() or stdout.strip() or f"{command_kind} command exited with {returncode}")[:1000],
            }
        ],
    }


def _timeout_result(command: str, timeout: int, duration: float, exc: subprocess.TimeoutExpired) -> dict:
    output = "\n".join(part.decode("utf-8", errors="replace") if isinstance(part, bytes) else (part or "") for part in [exc.stdout, exc.stderr] if part)
    log = "\n".join(part for part in [f"[RUN] {command}", f"[TIMEOUT] execution exceeded {timeout}s", output] if part)
    return {
        "status": "failed",
        "pass_rate": 0,
        "total_cases": 1,
        "passed_cases": 0,
        "failed_cases": 1,
        "duration": _format_seconds(duration),
        "log": log,
        "results": [{"case_title": "local command timeout", "status": "failed", "duration": _format_seconds(duration), "error_message": f"execution exceeded {timeout}s"}],
        "command": command,
        "requested_command": command,
    }


def _format_seconds(seconds: float) -> str:
    if seconds >= 60:
        minutes = int(seconds // 60)
        rest = seconds - minutes * 60
        return f"{minutes}m {rest:.1f}s"
    return f"{seconds:.1f}s"


def _int_env(name: str, default: int) -> int:
    try:
        return int(os.getenv(name, str(default)))
    except ValueError:
        return default
