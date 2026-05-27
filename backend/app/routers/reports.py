# 用途：提供测试报告列表、详情、生成和导出接口。
# 命名原因：reports 使用复数，表示测试报告资源集合接口。
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse

from app.database.session import dict_from_row, dicts_from_rows, get_connection
from app.schemas.product_ops import ReportGenerateRequest
from app.services.auth_service import require_demo_token
from app.services.report_export_service import export_report, generate_report, get_report_detail, list_reports as list_real_reports


router = APIRouter(dependencies=[Depends(require_demo_token)])


@router.get("")
def list_reports() -> list[dict]:
    return list_real_reports()


@router.post("/generate")
def create_report(payload: ReportGenerateRequest, user: dict = Depends(require_demo_token)) -> dict:
    return generate_report(payload.model_dump(), user)


@router.get("/{report_id}")
def get_report(report_id: int) -> dict:
    return get_report_detail(report_id)


@router.get("/{report_id}/export")
def download_report(report_id: int, format: str = "markdown") -> FileResponse:
    path, filename, media_type = export_report(report_id, format)
    return FileResponse(path, filename=filename, media_type=media_type)
