# 用途：验证第二阶段能力接口返回结构。
# 命名原因：test_ 前缀便于 pytest 发现，phase2 对应第二阶段能力。
from io import BytesIO

from fastapi.testclient import TestClient

from app.main import app


def auth_headers(client: TestClient) -> dict[str, str]:
    response = client.post(
        "/api/auth/login",
        json={"email": "demo@aitestflow.local", "password": "demo"},
    )
    assert response.status_code == 200
    return {"Authorization": f"Bearer {response.json()['token']}"}


def test_phase_two_demo_endpoints_are_available() -> None:
    client = TestClient(app)
    with client:
        headers = auth_headers(client)
        get_paths = [
            "/api/profile",
            "/api/integrations",
            "/api/agents",
            "/api/schedules",
            "/api/files",
            "/api/collaboration",
            "/api/permissions",
            "/api/devops",
            "/api/mobile-automation",
        ]
        for path in get_paths:
            response = client.get(path, headers=headers)
            assert response.status_code == 200, response.text

        profile = client.put(
            "/api/profile",
            headers=headers,
            json={
                "name": "Alex Chen",
                "role": "AI Test Engineer",
                "bio": "负责 AI 测试平台与自动化体系建设。",
                "timezone": "Asia/Shanghai",
                "theme": "system",
            },
        )
        assert profile.status_code == 200
        assert profile.json()["bio"] == "负责 AI 测试平台与自动化体系建设。"

        run = client.post("/api/agents/1/run", headers=headers)
        assert run.status_code == 200
        assert run.json()["status"] == "运行完成"

        upload = client.post(
            "/api/files/mock-upload",
            headers=headers,
            json={"name": "api-log.txt", "category": "失败日志"},
        )
        assert upload.status_code == 200
        assert upload.json()["status"] == "已解析"


def test_file_upload_preview_ai_summary_and_report_exports_use_readable_chinese() -> None:
    client = TestClient(app)
    with client:
        headers = auth_headers(client)

        upload = client.post(
            "/api/files/upload",
            headers=headers,
            data={"category": "失败日志", "entity_type": "requirement", "entity_id": "1"},
            files={"file": ("api-log.txt", BytesIO(b"ERROR payment callback duplicated\nTraceback: duplicate callback"), "text/plain")},
        )
        assert upload.status_code == 200, upload.text
        uploaded = upload.json()
        assert uploaded["status"] == "已解析"
        assert uploaded["parsed_status"] == "已解析"
        assert uploaded["category"] == "失败日志"

        preview = client.get(f"/api/files/{uploaded['id']}/preview", headers=headers)
        assert preview.status_code == 200, preview.text
        assert preview.json()["parsed_status"] == "已解析"
        assert "ERROR payment callback" in preview.json()["preview"]

        ai_summary = client.post(f"/api/files/{uploaded['id']}/ai-summary", headers=headers)
        assert ai_summary.status_code == 200, ai_summary.text
        summarized = ai_summary.json()
        assert summarized["ai_risk_level"] in {"低", "中", "高"}
        assert summarized["ai_summary"]
        assert summarized["ai_suggestions"]

        report = client.post(
            "/api/reports/generate",
            headers=headers,
            json={"title": "灵测AI 本机真实测试报告", "scope_type": "requirement", "scope_id": 1},
        )
        assert report.status_code == 200, report.text
        report_data = report.json()
        assert report_data["risk_level"] in {"低", "中", "高"}
        assert any(section["title"] == "附件证据" for section in report_data["sections"])
        assert any(item["id"] == uploaded["id"] for item in report_data["evidence"]["attachments"])

        export = client.get(f"/api/reports/{report_data['id']}/export?format=markdown", headers=headers)
        assert export.status_code == 200, export.text
        text = export.content.decode("utf-8")
        assert "综合通过率" in text
        assert "附件证据" in text
        assert "鐪" not in text
        assert "宸茶" not in text
        assert "闄勮" not in text
