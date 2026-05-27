# 用途：提供第二阶段扩展能力展示接口。
# 命名原因：phase2 表示第二阶段能力集合，沿用项目规划阶段命名。
from fastapi import APIRouter, Depends, File, Form, UploadFile
from fastapi.responses import FileResponse

from app.schemas.phase2 import FileLinkRequest, MockUploadRequest, ProfileUpdate
from app.services import file_service, phase2_service
from app.services.auth_service import require_demo_token


router = APIRouter(dependencies=[Depends(require_demo_token)])


@router.get("/profile")
def get_profile(user: dict = Depends(require_demo_token)) -> dict:
    return phase2_service.get_profile(user)


@router.put("/profile")
def update_profile(payload: ProfileUpdate, user: dict = Depends(require_demo_token)) -> dict:
    return phase2_service.update_profile(user, payload.model_dump())


@router.get("/integrations")
def get_integrations() -> dict:
    return phase2_service.integrations()


@router.get("/agents")
def get_agents() -> list[dict]:
    return phase2_service.agents()


@router.post("/agents/{agent_id}/run")
def run_agent(agent_id: int) -> dict:
    return phase2_service.run_agent(agent_id)


@router.get("/schedules")
def get_schedules() -> list[dict]:
    return phase2_service.schedules()


@router.get("/files")
def get_files(entity_type: str | None = None, entity_id: int | None = None) -> list[dict]:
    return file_service.list_files(entity_type=entity_type, entity_id=entity_id)


@router.post("/files/upload")
def upload_real_file(
    file: UploadFile = File(...),
    category: str = Form("通用附件"),
    entity_type: str | None = Form(None),
    entity_id: int | None = Form(None),
    user: dict = Depends(require_demo_token),
) -> dict:
    return file_service.upload_file(file, category=category, entity_type=entity_type, entity_id=entity_id, uploaded_by=user["name"])


@router.post("/files/mock-upload")
def upload_file(payload: MockUploadRequest, user: dict = Depends(require_demo_token)) -> dict:
    return file_service.create_compat_mock_file(payload.model_dump(), uploaded_by=user["name"])


@router.get("/files/{file_id}/preview")
def preview_file(file_id: int) -> dict:
    return file_service.preview_file(file_id)


@router.get("/files/{file_id}/download")
def download_file(file_id: int) -> FileResponse:
    path, filename, media_type = file_service.file_download_path(file_id)
    return FileResponse(path, filename=filename, media_type=media_type)


@router.delete("/files/{file_id}")
def delete_file(file_id: int) -> dict:
    return file_service.delete_file(file_id)


@router.post("/files/{file_id}/reparse")
def reparse_file(file_id: int) -> dict:
    return file_service.reparse_file(file_id)


@router.post("/files/{file_id}/ai-summary")
def summarize_file(file_id: int) -> dict:
    return file_service.ai_summary(file_id)


@router.put("/files/{file_id}/link")
def link_file(file_id: int, payload: FileLinkRequest) -> dict:
    return file_service.link_file(file_id, payload.entity_type, payload.entity_id)


@router.get("/files/{file_id}")
def get_file(file_id: int) -> dict:
    return file_service.get_file(file_id)


@router.get("/collaboration")
def get_collaboration() -> dict:
    return phase2_service.collaboration()


@router.get("/permissions")
def get_permissions() -> list[dict]:
    return phase2_service.permissions()


@router.get("/devops")
def get_devops() -> dict:
    return phase2_service.devops()


@router.get("/mobile-automation")
def get_mobile_automation() -> dict:
    return phase2_service.mobile_automation()
