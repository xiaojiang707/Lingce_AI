# 用途：验证 Jenkins 未配置时不会生成假的构建记录。
# 命名原因：test_ 前缀便于 pytest 发现，service 表示聚焦服务层逻辑。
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

from app.services import devops_service


def test_jenkins_pipeline_without_local_config_fails_without_fake_build(monkeypatch):
    monkeypatch.delenv("JENKINS_URL", raising=False)
    monkeypatch.delenv("JENKINS_USER", raising=False)
    monkeypatch.delenv("JENKINS_TOKEN", raising=False)
    monkeypatch.setattr(
        devops_service,
        "get_pipeline",
        lambda pipeline_id: {
            "id": pipeline_id,
            "name": "Nightly Regression",
            "provider": "jenkins",
            "config_ref": "nightly-regression",
        },
    )

    def fail_if_build_is_written():
        raise AssertionError("Jenkins without local config must not write a fake build")

    monkeypatch.setattr(devops_service, "get_connection", fail_if_build_is_written)

    with pytest.raises(HTTPException) as exc_info:
        devops_service.trigger_pipeline(10)

    assert exc_info.value.status_code == 400
    assert "Jenkins is not configured" in exc_info.value.detail
