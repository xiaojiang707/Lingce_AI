# 用途：实现文件上传、解析、预览、关联和 AI 摘要逻辑。
# 命名原因：file_service 表示文件上传、解析和预览服务。
from __future__ import annotations

import csv
import hashlib
import io
import json
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from fastapi import HTTPException, UploadFile

from app.database.session import BASE_DIR, dict_from_row, dicts_from_rows, get_connection
from app.services.llm_gateway import invoke_chat


STORAGE_DIR = BASE_DIR.parent / "storage" / "uploads"
TEXT_EXTENSIONS = {".txt", ".log", ".md", ".json", ".csv"}
EXCEL_EXTENSIONS = {".xlsx", ".xlsm"}
MAX_PARSE_BYTES = 1024 * 1024
MAX_EXCEL_ROWS = 80


@dataclass
class ParseResult:
    status: str
    text: str = ""
    error: str = ""
    summary: str = ""
    page_count: int = 0
    sheet_count: int = 0
    line_count: int = 0
    metadata: dict[str, Any] = field(default_factory=dict)


def ensure_storage() -> None:
    STORAGE_DIR.mkdir(parents=True, exist_ok=True)


def list_files(entity_type: str | None = None, entity_id: int | None = None) -> list[dict[str, Any]]:
    sql = "SELECT * FROM files"
    params: list[Any] = []
    where: list[str] = []
    if entity_type:
        where.append("entity_type = ?")
        params.append(entity_type)
    if entity_id is not None:
        where.append("entity_id = ?")
        params.append(entity_id)
    if where:
        sql += " WHERE " + " AND ".join(where)
    sql += " ORDER BY id DESC"
    with get_connection() as conn:
        rows = conn.execute(sql, params).fetchall()
        return [_enrich_file(item) for item in dicts_from_rows(rows)]


def list_entity_attachments(entity_type: str, entity_id: int) -> list[dict[str, Any]]:
    return list_files(entity_type=entity_type, entity_id=entity_id)


def get_file(file_id: int) -> dict[str, Any]:
    with get_connection() as conn:
        row = conn.execute("SELECT * FROM files WHERE id = ?", (file_id,)).fetchone()
    item = dict_from_row(row)
    if not item:
        raise HTTPException(status_code=404, detail="File not found")
    return _enrich_file(item)


def upload_file(
    file: UploadFile,
    *,
    category: str,
    entity_type: str | None = None,
    entity_id: int | None = None,
    uploaded_by: str = "",
) -> dict[str, Any]:
    ensure_storage()
    original_name = Path(file.filename or "upload.bin").name
    suffix = Path(original_name).suffix.lower()
    stored_name = f"{uuid.uuid4().hex}{suffix}"
    storage_path = STORAGE_DIR / stored_name
    digest = hashlib.sha256()
    size_bytes = 0

    with storage_path.open("wb") as target:
        while True:
            chunk = file.file.read(1024 * 1024)
            if not chunk:
                break
            size_bytes += len(chunk)
            digest.update(chunk)
            target.write(chunk)

    parsed = parse_path(storage_path, suffix)
    status = "已解析" if parsed.status == "已解析" else "已存储"
    with get_connection() as conn:
        cursor = conn.execute(
            """
            INSERT INTO files
                (name, category, status, size, original_name, stored_name, storage_path, content_type, hash_sha256, entity_type, entity_id, parsed_text, parsed_status, uploaded_by, parse_error, summary, page_count, sheet_count, line_count, metadata_json)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                original_name,
                category,
                status,
                _format_size(size_bytes),
                original_name,
                stored_name,
                str(storage_path),
                file.content_type or "application/octet-stream",
                digest.hexdigest(),
                entity_type or "",
                entity_id,
                parsed.text,
                parsed.status,
                uploaded_by,
                parsed.error,
                parsed.summary,
                parsed.page_count,
                parsed.sheet_count,
                parsed.line_count,
                json.dumps(parsed.metadata, ensure_ascii=False),
            ),
        )
        conn.commit()
        row = conn.execute("SELECT * FROM files WHERE id = ?", (cursor.lastrowid,)).fetchone()
    return _enrich_file(dict_from_row(row) or {})


def create_compat_mock_file(payload: dict[str, Any], uploaded_by: str = "") -> dict[str, Any]:
    ensure_storage()
    name = payload.get("name") or f"mock-upload-{uuid.uuid4().hex}.md"
    category = payload.get("category") or "AI 分析附件"
    content = f"# {name}\n\n这是由兼容接口创建的本地演示文件，已经写入真实文件存储。\n"
    stored_name = f"{uuid.uuid4().hex}-{Path(name).name}"
    storage_path = STORAGE_DIR / stored_name
    storage_path.write_text(content, encoding="utf-8")
    digest = hashlib.sha256(content.encode("utf-8")).hexdigest()
    parsed = parse_path(storage_path, ".md")
    with get_connection() as conn:
        cursor = conn.execute(
            """
            INSERT INTO files
                (name, category, status, size, original_name, stored_name, storage_path, content_type, hash_sha256, entity_type, entity_id, parsed_text, parsed_status, uploaded_by, parse_error, summary, page_count, sheet_count, line_count, metadata_json)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                name,
                category,
                "已解析",
                _format_size(len(content.encode("utf-8"))),
                name,
                stored_name,
                str(storage_path),
                "text/markdown",
                digest,
                payload.get("entity_type") or "",
                payload.get("entity_id"),
                parsed.text,
                parsed.status,
                uploaded_by,
                parsed.error,
                parsed.summary,
                parsed.page_count,
                parsed.sheet_count,
                parsed.line_count,
                json.dumps(parsed.metadata, ensure_ascii=False),
            ),
        )
        conn.commit()
        row = conn.execute("SELECT * FROM files WHERE id = ?", (cursor.lastrowid,)).fetchone()
    return _enrich_file(dict_from_row(row) or {})


def delete_file(file_id: int) -> dict[str, Any]:
    item = get_file(file_id)
    storage_path = _safe_storage_path(item)
    with get_connection() as conn:
        conn.execute("DELETE FROM files WHERE id = ?", (file_id,))
        conn.commit()
    if storage_path and storage_path.exists():
        storage_path.unlink()
    return {"deleted": True, "id": file_id}


def link_file(file_id: int, entity_type: str, entity_id: int | None) -> dict[str, Any]:
    if entity_type not in {"requirement", "bug", "test_case", "report", ""}:
        raise HTTPException(status_code=400, detail="Unsupported entity_type")
    get_file(file_id)
    with get_connection() as conn:
        conn.execute("UPDATE files SET entity_type = ?, entity_id = ? WHERE id = ?", (entity_type, entity_id, file_id))
        conn.commit()
    return get_file(file_id)


def reparse_file(file_id: int) -> dict[str, Any]:
    item = get_file(file_id)
    path = _safe_storage_path(item)
    if not path or not path.exists():
        raise HTTPException(status_code=404, detail="Stored file not found on disk")
    parsed = parse_path(path, path.suffix.lower())
    with get_connection() as conn:
        conn.execute(
            """
            UPDATE files
            SET parsed_text = ?, parsed_status = ?, parse_error = ?, summary = ?, page_count = ?, sheet_count = ?, line_count = ?, metadata_json = ?, status = ?
            WHERE id = ?
            """,
            (
                parsed.text,
                parsed.status,
                parsed.error,
                parsed.summary,
                parsed.page_count,
                parsed.sheet_count,
                parsed.line_count,
                json.dumps(parsed.metadata, ensure_ascii=False),
                "已解析" if parsed.status == "已解析" else "已存储",
                file_id,
            ),
        )
        conn.commit()
    return get_file(file_id)


def preview_file(file_id: int) -> dict[str, Any]:
    item = get_file(file_id)
    return {
        "id": item["id"],
        "name": item.get("original_name") or item.get("name"),
        "parsed_status": item.get("parsed_status"),
        "summary": item.get("summary"),
        "parse_error": item.get("parse_error"),
        "page_count": item.get("page_count") or 0,
        "sheet_count": item.get("sheet_count") or 0,
        "line_count": item.get("line_count") or 0,
        "metadata": item.get("metadata"),
        "ai_summary": item.get("ai_summary"),
        "ai_risk_level": item.get("ai_risk_level"),
        "ai_suggestions": item.get("ai_suggestions"),
        "ai_analyzed_at": item.get("ai_analyzed_at"),
        "preview": item.get("parsed_text") or "",
    }


def ai_summary(file_id: int) -> dict[str, Any]:
    item = get_file(file_id)
    text = (item.get("parsed_text") or item.get("summary") or item.get("parse_error") or "").strip()
    if not text:
        summary = "文件已存储，但暂未提取到可用于 AI 分析的文本内容。"
        risk_level = "低"
        suggestions = ["重新解析文件", "确认文件是否为图片型内容", "必要时补充文本日志或说明"]
    else:
        result = invoke_chat(
            "你是 灵测AI 的资深测试分析专家。请用中文输出可直接落地的测试证据分析。",
            _file_ai_prompt(item, text[:8000]),
            temperature=0.2,
        )
        if result.mode == "live" and result.content:
            summary, risk_level, suggestions = _parse_ai_file_result(result.content)
        else:
            summary, risk_level, suggestions = _mock_file_ai_summary(item, text)
            if result.fallback_reason:
                summary = f"{summary}（已使用本地兜底分析：{result.fallback_reason}）"

    with get_connection() as conn:
        conn.execute(
            """
            UPDATE files
            SET ai_summary = ?, ai_risk_level = ?, ai_suggestions_json = ?, ai_analyzed_at = CURRENT_TIMESTAMP
            WHERE id = ?
            """,
            (summary, risk_level, json.dumps(suggestions, ensure_ascii=False), file_id),
        )
        conn.commit()
    return get_file(file_id)


def file_download_path(file_id: int) -> tuple[Path, str, str]:
    item = get_file(file_id)
    path = _safe_storage_path(item)
    if not path or not path.exists():
        raise HTTPException(status_code=404, detail="Stored file not found on disk")
    return path, item.get("original_name") or item.get("name") or path.name, item.get("content_type") or "application/octet-stream"


def parse_path(path: Path, suffix: str) -> ParseResult:
    try:
        if suffix in TEXT_EXTENSIONS:
            return _parse_text_file(path, suffix)
        if suffix == ".docx":
            return _parse_docx(path)
        if suffix in EXCEL_EXTENSIONS:
            return _parse_excel(path)
        if suffix == ".pdf":
            return _parse_pdf(path)
        return ParseResult(status="暂不支持预览", summary="文件已存储，当前格式暂不支持文本预览。", metadata={"extension": suffix})
    except Exception as exc:
        return ParseResult(status="解析失败", error=str(exc), summary="文件已存储，但解析过程中出现错误。", metadata={"extension": suffix})


def _parse_text_file(path: Path, suffix: str) -> ParseResult:
    data = path.read_bytes()[:MAX_PARSE_BYTES]
    text = data.decode("utf-8", errors="replace")
    metadata: dict[str, Any] = {"extension": suffix}
    if suffix == ".json":
        try:
            parsed_json = json.loads(text)
            text = json.dumps(parsed_json, ensure_ascii=False, indent=2)
            metadata["json_type"] = type(parsed_json).__name__
        except json.JSONDecodeError as exc:
            metadata["json_error"] = str(exc)
    if suffix == ".csv":
        rows = list(csv.reader(io.StringIO(text)))
        preview_rows = rows[:80]
        text = "\n".join(" | ".join(cell for cell in row) for row in preview_rows)
        metadata["rows_previewed"] = len(preview_rows)
        metadata["columns"] = len(rows[0]) if rows else 0
    line_count = len(text.splitlines())
    return ParseResult(status="已解析", text=text, summary=_summarize(text), line_count=line_count, metadata=metadata)


def _parse_docx(path: Path) -> ParseResult:
    from docx import Document

    document = Document(path)
    parts: list[str] = []
    for paragraph in document.paragraphs:
        if paragraph.text.strip():
            parts.append(paragraph.text.strip())
    for table_index, table in enumerate(document.tables, start=1):
        parts.append(f"[表格 {table_index}]")
        for row in table.rows[:80]:
            parts.append(" | ".join(cell.text.strip() for cell in row.cells))
    text = "\n".join(parts)
    return ParseResult(
        status="已解析",
        text=text,
        summary=_summarize(text),
        line_count=len(text.splitlines()),
        metadata={"paragraphs": len(document.paragraphs), "tables": len(document.tables), "extension": ".docx"},
    )


def _parse_excel(path: Path) -> ParseResult:
    from openpyxl import load_workbook

    workbook = load_workbook(path, read_only=True, data_only=True)
    parts: list[str] = []
    sheet_meta: list[dict[str, Any]] = []
    for sheet in workbook.worksheets:
        parts.append(f"## Sheet: {sheet.title}")
        rows_previewed = 0
        for row in sheet.iter_rows(max_row=MAX_EXCEL_ROWS, values_only=True):
            rows_previewed += 1
            parts.append(" | ".join("" if cell is None else str(cell) for cell in row))
        sheet_meta.append({"name": sheet.title, "max_row": sheet.max_row, "max_column": sheet.max_column, "rows_previewed": rows_previewed})
    workbook.close()
    text = "\n".join(parts)
    return ParseResult(
        status="已解析",
        text=text,
        summary=_summarize(text),
        sheet_count=len(sheet_meta),
        line_count=len(text.splitlines()),
        metadata={"sheets": sheet_meta, "extension": path.suffix.lower()},
    )


def _parse_pdf(path: Path) -> ParseResult:
    from pypdf import PdfReader

    reader = PdfReader(str(path))
    parts: list[str] = []
    for index, page in enumerate(reader.pages, start=1):
        page_text = page.extract_text() or ""
        if page_text.strip():
            parts.append(f"## 第 {index} 页\n{page_text.strip()}")
    text = "\n\n".join(parts)
    return ParseResult(
        status="已解析" if text else "解析为空",
        text=text,
        summary=_summarize(text) if text else "PDF 已读取，但未提取到可用文本，可能是扫描件或图片型 PDF。",
        page_count=len(reader.pages),
        line_count=len(text.splitlines()),
        metadata={"pages": len(reader.pages), "extension": ".pdf"},
    )


def _safe_storage_path(item: dict[str, Any]) -> Path | None:
    raw = item.get("storage_path")
    if not raw:
        return None
    path = Path(raw).resolve()
    root = STORAGE_DIR.resolve()
    if root not in path.parents and path != root:
        raise HTTPException(status_code=400, detail="Unsafe file path")
    return path


def _enrich_file(item: dict[str, Any]) -> dict[str, Any]:
    item["download_url"] = f"/api/files/{item['id']}/download" if item.get("id") else ""
    item["preview"] = (item.get("parsed_text") or "")[:4000]
    raw_metadata = item.get("metadata_json")
    try:
        item["metadata"] = json.loads(raw_metadata) if raw_metadata else {}
    except json.JSONDecodeError:
        item["metadata"] = {}
    raw_suggestions = item.get("ai_suggestions_json")
    try:
        item["ai_suggestions"] = json.loads(raw_suggestions) if raw_suggestions else []
    except json.JSONDecodeError:
        item["ai_suggestions"] = []
    return item


def _file_ai_prompt(item: dict[str, Any], text: str) -> str:
    category = item.get("category") or "其他证据"
    return f"""请分析下面这个测试附件。

文件名：{item.get('original_name') or item.get('name')}
附件分类：{category}
关联对象：{item.get('entity_type') or '未关联'} #{item.get('entity_id') or '-'}

请严格按以下格式输出：
摘要：一句话说明这个文件对测试工作的价值。
风险等级：低/中/高
建议：
- 建议 1
- 建议 2
- 建议 3

重点规则：
- 如果是失败日志，提取失败原因、影响范围、回归建议。
- 如果是需求文档，提取测试点、遗漏验收项、风险模块。
- 如果是接口响应，提取状态码、字段异常、兼容性风险。

文件内容：
{text}
"""


def _parse_ai_file_result(content: str) -> tuple[str, str, list[str]]:
    summary = ""
    risk_level = "中"
    suggestions: list[str] = []
    for raw in content.splitlines():
        line = raw.strip()
        if not line:
            continue
        if line.startswith("摘要"):
            summary = line.split("：", 1)[-1].split(":", 1)[-1].strip() or line
        elif line.startswith("风险等级"):
            value = line.split("：", 1)[-1].split(":", 1)[-1].strip()
            risk_level = value if value in {"低", "中", "高"} else risk_level
        elif line.startswith(("- ", "* ")):
            suggestions.append(line[2:].strip())
        elif len(line) > 2 and line[0].isdigit() and line[1] in {".", "、"}:
            suggestions.append(line[2:].strip())
    if not summary:
        summary = content.strip().splitlines()[0][:220] if content.strip() else "AI 已完成附件分析。"
    return summary[:500], risk_level, suggestions[:5] or ["查看解析预览", "补充关联需求或 Bug", "纳入报告证据"]


def _mock_file_ai_summary(item: dict[str, Any], text: str) -> tuple[str, str, list[str]]:
    category = item.get("category") or ""
    lowered = f"{category} {item.get('original_name') or item.get('name')}".lower()
    if "日志" in category or "log" in lowered or "失败" in category:
        return (
            "日志中包含可用于定位失败原因的执行证据，建议重点核对失败断言、接口响应和环境配置。",
            "高" if any(keyword in text.lower() for keyword in ["fail", "error", "exception", "traceback", "critical"]) else "中",
            ["提取失败用例和错误堆栈", "关联到对应 Bug 或回归用例", "修复后将该日志场景纳入自动化回归"],
        )
    if "需求" in category:
        return (
            "需求文档可作为测试设计依据，建议补齐边界条件、异常流程和验收标准。",
            "中",
            ["拆解主流程和异常流测试点", "补充可量化验收标准", "生成关联测试用例并进入评审"],
        )
    if "接口" in category:
        return (
            "接口响应可用于验证字段结构、状态码和兼容性风险。",
            "中",
            ["检查状态码和错误码约定", "补充空值、缺字段和类型变更验证", "沉淀为接口自动化断言"],
        )
    return (
        "该附件已作为测试证据存档，可在报告中用于补充可追溯说明。",
        "低",
        ["确认关联对象是否正确", "必要时补充更完整的文本说明", "在发布报告中引用该证据"],
    )


def _summarize(text: str) -> str:
    compact = " ".join(line.strip() for line in text.splitlines() if line.strip())
    if not compact:
        return "未提取到可用文本。"
    return compact[:280] + ("..." if len(compact) > 280 else "")


def _format_size(size_bytes: int) -> str:
    if size_bytes >= 1024 * 1024:
        return f"{size_bytes / 1024 / 1024:.1f} MB"
    if size_bytes >= 1024:
        return f"{size_bytes / 1024:.1f} KB"
    return f"{size_bytes} B"
