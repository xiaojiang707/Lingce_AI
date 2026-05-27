# 用途：实现测试报告数据组装和 Markdown/HTML 导出逻辑。
# 命名原因：report_export_service 表示报告导出服务，命名突出 export 职责。
from __future__ import annotations

import html
import re
from pathlib import Path
from typing import Any

from fastapi import HTTPException

from app.database.session import BASE_DIR, dict_from_row, dicts_from_rows, get_connection


REPORT_DIR = BASE_DIR.parent / "storage" / "reports"
SUPPORTED_SCOPES = {"all", "iteration", "requirement", "bug", "automation_run", "execution_run"}


def ensure_storage() -> None:
    REPORT_DIR.mkdir(parents=True, exist_ok=True)


def list_reports() -> list[dict[str, Any]]:
    with get_connection() as conn:
        rows = conn.execute("SELECT * FROM reports ORDER BY id DESC").fetchall()
        return dicts_from_rows(rows)


def generate_report(payload: dict[str, Any], actor: dict | None = None) -> dict[str, Any]:
    scope_type = payload.get("scope_type") or "all"
    scope_id = payload.get("scope_id")
    if scope_type not in SUPPORTED_SCOPES:
        raise HTTPException(status_code=400, detail="Unsupported report scope")
    aggregate = build_report_payload(scope_type=scope_type, scope_id=scope_id)
    report_title = payload.get("title") or aggregate["report"]["title"]
    report = aggregate["report"]
    with get_connection() as conn:
        cursor = conn.execute(
            """
            INSERT INTO reports (title, pass_rate, bug_count, risk_level, ai_summary, scope_type, scope_id)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (report_title, report["pass_rate"], report["bug_count"], report["risk_level"], report["ai_summary"], scope_type, scope_id),
        )
        conn.execute(
            "INSERT INTO notifications (title, content, tone, read) VALUES (?, ?, ?, 0)",
            ("真实测试报告已生成", f"{actor.get('name', '用户') if actor else '用户'} 生成了报告：{report_title}", "green"),
        )
        conn.commit()
        created = dict_from_row(conn.execute("SELECT * FROM reports WHERE id = ?", (cursor.lastrowid,)).fetchone())
    return get_report_detail(created["id"])


def get_report_detail(report_id: int, scope_type: str | None = None, scope_id: int | None = None) -> dict[str, Any]:
    payload = get_report_payload(report_id, scope_type=scope_type, scope_id=scope_id)
    report = dict(payload["report"])
    report["sections"] = payload["sections"]
    report["metrics"] = payload["metrics"]
    report["evidence"] = payload["evidence"]
    return report


def get_report_payload(report_id: int, scope_type: str | None = None, scope_id: int | None = None) -> dict[str, Any]:
    with get_connection() as conn:
        report = dict_from_row(conn.execute("SELECT * FROM reports WHERE id = ?", (report_id,)).fetchone())
        if not report:
            raise HTTPException(status_code=404, detail="Report not found")
    actual_scope_type = scope_type or report.get("scope_type") or "all"
    actual_scope_id = scope_id if scope_id is not None else report.get("scope_id")
    payload = build_report_payload(scope_type=actual_scope_type, scope_id=actual_scope_id)
    payload["report"] = {**payload["report"], **report}
    payload["report"]["pass_rate"] = payload["metrics"]["overall_pass_rate"]
    payload["report"]["bug_count"] = payload["metrics"]["bug_count"]
    payload["report"]["risk_level"] = payload["metrics"]["risk_level"]
    payload["report"]["ai_summary"] = payload["summary"]
    payload["report"]["title"] = _brand_text(payload["report"].get("title", ""))
    payload["report"]["scope_type"] = actual_scope_type
    payload["report"]["scope_id"] = actual_scope_id
    return payload


def build_report_payload(scope_type: str = "all", scope_id: int | None = None) -> dict[str, Any]:
    with get_connection() as conn:
        requirements = _scoped_requirements(conn, scope_type, scope_id)
        test_cases = _scoped_test_cases(conn, scope_type, scope_id)
        bugs = _scoped_bugs(conn, scope_type, scope_id)
        automation_runs = _scoped_automation_runs(conn, scope_type, scope_id)
        test_runs = _scoped_test_runs(conn, scope_type, scope_id)
        test_results = _scoped_test_results(conn, scope_type, scope_id)
        regression_runs = _scoped_regression_runs(conn, scope_type, scope_id)
        attachments = _scoped_attachments(conn, scope_type, scope_id)

    passed_cases = len([case for case in test_cases if case.get("status") in ("通过", "passed")])
    failed_cases = len([case for case in test_cases if case.get("status") in ("失败", "failed")])
    executed_cases = passed_cases + failed_cases
    case_pass_rate = round((passed_cases / executed_cases) * 100) if executed_cases else 0
    run_rates = [int(run.get("pass_rate") or 0) for run in [*automation_runs, *test_runs] if run.get("pass_rate") is not None]
    run_pass_rate = round(sum(run_rates) / len(run_rates)) if run_rates else 0
    overall_pass_rate = run_pass_rate or case_pass_rate or 0
    open_bugs = [bug for bug in bugs if bug.get("status") not in ("已关闭", "已解决")]
    critical_bugs = [bug for bug in bugs if bug.get("severity") == "Critical"]
    high_bugs = [bug for bug in bugs if bug.get("severity") == "High"]
    risk_level = "高" if critical_bugs or len(open_bugs) >= 5 else ("中" if high_bugs or len(open_bugs) >= 2 or overall_pass_rate < 90 else "低")
    summary = f"本报告基于 {len(requirements)} 条需求、{len(test_cases)} 条用例、{len(bugs)} 个 Bug、{len(automation_runs) + len(test_runs)} 次执行记录和 {len(attachments)} 个附件证据生成。"

    metrics = {
        "requirement_count": len(requirements),
        "test_case_count": len(test_cases),
        "bug_count": len(bugs),
        "open_bug_count": len(open_bugs),
        "critical_bug_count": len(critical_bugs),
        "case_pass_rate": case_pass_rate,
        "run_pass_rate": run_pass_rate,
        "overall_pass_rate": overall_pass_rate,
        "attachment_count": len(attachments),
        "risk_level": risk_level,
    }
    sections = [
        {"title": "质量总览", "content": f"{summary} 当前综合通过率 {overall_pass_rate}%，开放 Bug {len(open_bugs)} 个，发布风险为{risk_level}。"},
        {"title": "需求覆盖", "content": _status_summary(requirements, "status", "需求状态")},
        {"title": "用例执行", "content": f"用例总数 {len(test_cases)}，已通过 {passed_cases}，失败 {failed_cases}。评审状态：{_compact_counts(test_cases, 'review_status')}"},
        {"title": "Bug 风险", "content": f"Bug 总数 {len(bugs)}，Critical {len(critical_bugs)}，High {len(high_bugs)}，开放 {len(open_bugs)}。状态分布：{_compact_counts(bugs, 'status')}"},
        {"title": "自动化证据", "content": _run_summary(automation_runs, test_runs, test_results, regression_runs)},
        {"title": "附件证据", "content": _attachment_summary(attachments)},
        {"title": "发布建议", "content": _release_advice(risk_level, open_bugs, overall_pass_rate, attachments)},
    ]
    evidence = {
        "requirements": requirements[:20],
        "testCases": test_cases[:30],
        "bugs": bugs[:30],
        "automationRuns": automation_runs,
        "testRuns": test_runs,
        "testResults": test_results,
        "regressionRuns": regression_runs,
        "attachments": attachments[:30],
    }
    return {
        "report": {
            "title": _default_report_title(scope_type, scope_id),
            "pass_rate": overall_pass_rate,
            "bug_count": len(bugs),
            "risk_level": risk_level,
            "ai_summary": summary,
            "scope_type": scope_type,
            "scope_id": scope_id,
        },
        "summary": summary,
        "metrics": metrics,
        "sections": sections,
        "evidence": evidence,
    }


def export_report(report_id: int, fmt: str) -> tuple[Path, str, str]:
    ensure_storage()
    fmt = (fmt or "markdown").lower()
    payload = get_report_payload(report_id)
    slug = _slugify(payload["report"]["title"])
    if fmt in {"markdown", "md", "text", "txt"}:
        path = REPORT_DIR / f"report-{report_id}-{slug}.md"
        path.write_text(render_markdown(payload), encoding="utf-8")
        return path, path.name, "text/markdown; charset=utf-8"
    if fmt == "html":
        path = REPORT_DIR / f"report-{report_id}-{slug}.html"
        path.write_text(render_html(payload), encoding="utf-8")
        return path, path.name, "text/html; charset=utf-8"
    if fmt == "pdf":
        path = REPORT_DIR / f"report-{report_id}-{slug}.pdf"
        render_pdf(payload, path)
        return path, path.name, "application/pdf"
    if fmt in {"docx", "word"}:
        path = REPORT_DIR / f"report-{report_id}-{slug}.docx"
        render_docx(payload, path)
        return path, path.name, "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    raise HTTPException(status_code=400, detail="Unsupported export format")


def render_markdown(payload: dict[str, Any]) -> str:
    report = payload["report"]
    lines = [
        f"# {report['title']}",
        "",
        f"- 综合通过率：{report['pass_rate']}%",
        f"- Bug 数量：{report['bug_count']}",
        f"- 风险等级：{report['risk_level']}",
        f"- 报告范围：{_scope_label(report.get('scope_type'), report.get('scope_id'))}",
        f"- 生成时间：{report.get('created_at', '')}",
        "",
    ]
    for section in payload["sections"]:
        lines.extend([f"## {section['title']}", "", section["content"], ""])
    lines.extend(_markdown_evidence(payload))
    return "\n".join(lines).strip() + "\n"


def render_html(payload: dict[str, Any]) -> str:
    report = payload["report"]
    metrics = payload["metrics"]
    section_html = "\n".join(
        f"<section><h2>{html.escape(section['title'])}</h2><p>{html.escape(section['content'])}</p></section>"
        for section in payload["sections"]
    )
    bug_rows = _html_rows(payload["evidence"]["bugs"][:12], ["title", "severity", "status", "assignee"])
    attachment_rows = "\n".join(
        f"<tr><td>{html.escape(str(item.get('category') or ''))}</td><td>{html.escape(str(item.get('original_name') or item.get('name') or ''))}</td><td>{html.escape(str(item.get('parsed_status') or ''))}</td><td>{html.escape(str(item.get('ai_summary') or item.get('summary') or ''))}</td></tr>"
        for item in payload["evidence"]["attachments"][:12]
    )
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8" />
  <title>{html.escape(report['title'])}</title>
  <style>
    body {{ margin: 0; padding: 48px; background: #f5f7fb; color: #101828; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif; }}
    .report {{ max-width: 1080px; margin: 0 auto; background: #fff; border-radius: 28px; padding: 44px; box-shadow: 0 24px 80px rgba(15, 23, 42, .12); }}
    h1 {{ margin: 0 0 10px; font-size: 34px; }}
    .subtitle {{ color: #667085; line-height: 1.7; }}
    .meta {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 16px; margin: 30px 0; }}
    .card {{ border: 1px solid #e4e7ec; border-radius: 18px; padding: 18px; background: #fcfcfd; }}
    .label {{ color: #667085; font-size: 13px; }}
    .value {{ margin-top: 8px; font-size: 28px; font-weight: 700; }}
    section {{ border-top: 1px solid #eaecf0; padding-top: 22px; margin-top: 22px; }}
    p {{ line-height: 1.8; color: #344054; }}
    table {{ width: 100%; border-collapse: collapse; margin-top: 16px; font-size: 14px; }}
    th, td {{ border-bottom: 1px solid #eaecf0; padding: 12px; text-align: left; vertical-align: top; }}
    th {{ color: #475467; background: #f9fafb; }}
  </style>
</head>
<body>
  <main class="report">
    <h1>{html.escape(report['title'])}</h1>
    <p class="subtitle">灵测AI 真实数据测试报告 · {_scope_label(report.get('scope_type'), report.get('scope_id'))}</p>
    <div class="meta">
      <div class="card"><div class="label">综合通过率</div><div class="value">{report['pass_rate']}%</div></div>
      <div class="card"><div class="label">Bug 数量</div><div class="value">{report['bug_count']}</div></div>
      <div class="card"><div class="label">风险等级</div><div class="value">{html.escape(str(report['risk_level']))}</div></div>
      <div class="card"><div class="label">附件证据</div><div class="value">{metrics['attachment_count']}</div></div>
    </div>
    {section_html}
    <section><h2>Bug 证据</h2><table><thead><tr><th>标题</th><th>严重级别</th><th>状态</th><th>负责人</th></tr></thead><tbody>{bug_rows}</tbody></table></section>
    <section><h2>附件证据</h2><table><thead><tr><th>分类</th><th>文件</th><th>解析状态</th><th>AI/解析摘要</th></tr></thead><tbody>{attachment_rows}</tbody></table></section>
  </main>
</body>
</html>"""


def render_pdf(payload: dict[str, Any], path: Path) -> None:
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.cidfonts import UnicodeCIDFont
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

    pdfmetrics.registerFont(UnicodeCIDFont("STSong-Light"))
    doc = SimpleDocTemplate(str(path), pagesize=A4, title=payload["report"]["title"])
    styles = getSampleStyleSheet()
    for style in styles.byName.values():
        style.fontName = "STSong-Light"
    story = [Paragraph(payload["report"]["title"], styles["Title"]), Spacer(1, 14)]
    story.append(Paragraph(f"综合通过率：{payload['report']['pass_rate']}% | Bug：{payload['report']['bug_count']} | 风险：{payload['report']['risk_level']}", styles["Normal"]))
    story.append(Spacer(1, 12))
    for section in payload["sections"]:
        story.append(Paragraph(section["title"], styles["Heading2"]))
        story.append(Paragraph(section["content"], styles["BodyText"]))
        story.append(Spacer(1, 10))
    if payload["evidence"]["attachments"]:
        table = Table([["分类", "文件", "解析", "摘要"], *[
            [item.get("category") or "", item.get("original_name") or item.get("name") or "", item.get("parsed_status") or "", item.get("ai_summary") or item.get("summary") or ""]
            for item in payload["evidence"]["attachments"][:8]
        ]])
        table.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#E5E7EB")), ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CBD5E1"))]))
        story.append(table)
    doc.build(story)


def render_docx(payload: dict[str, Any], path: Path) -> None:
    from docx import Document

    document = Document()
    report = payload["report"]
    document.add_heading(report["title"], 0)
    document.add_paragraph(f"灵测AI 真实数据测试报告 · {_scope_label(report.get('scope_type'), report.get('scope_id'))}")
    table = document.add_table(rows=1, cols=4)
    headers = table.rows[0].cells
    headers[0].text = f"综合通过率：{report['pass_rate']}%"
    headers[1].text = f"Bug 数量：{report['bug_count']}"
    headers[2].text = f"风险等级：{report['risk_level']}"
    headers[3].text = f"附件证据：{payload['metrics']['attachment_count']}"
    for section in payload["sections"]:
        document.add_heading(section["title"], level=1)
        document.add_paragraph(section["content"])
    if payload["evidence"]["attachments"]:
        document.add_heading("附件证据", level=1)
        attachment_table = document.add_table(rows=1, cols=4)
        for cell, text in zip(attachment_table.rows[0].cells, ["分类", "文件", "解析状态", "AI/解析摘要"]):
            cell.text = text
        for item in payload["evidence"]["attachments"][:12]:
            row = attachment_table.add_row().cells
            row[0].text = str(item.get("category") or "")
            row[1].text = str(item.get("original_name") or item.get("name") or "")
            row[2].text = str(item.get("parsed_status") or "")
            row[3].text = str(item.get("ai_summary") or item.get("summary") or "")
    document.save(path)


def _scoped_requirements(conn, scope_type: str, scope_id: int | None) -> list[dict[str, Any]]:
    if scope_type == "iteration" and scope_id is not None:
        rows = conn.execute("SELECT * FROM requirements WHERE iteration_id = ? ORDER BY id DESC", (scope_id,)).fetchall()
    elif scope_type == "requirement" and scope_id is not None:
        rows = conn.execute("SELECT * FROM requirements WHERE id = ? ORDER BY id DESC", (scope_id,)).fetchall()
    elif scope_type == "bug" and scope_id is not None:
        bug = dict_from_row(conn.execute("SELECT * FROM bugs WHERE id = ?", (scope_id,)).fetchone()) or {}
        rows = conn.execute("SELECT * FROM requirements WHERE id = ? ORDER BY id DESC", (bug.get("requirement_id") or 0,)).fetchall()
    else:
        rows = conn.execute("SELECT * FROM requirements ORDER BY id DESC").fetchall()
    return dicts_from_rows(rows)


def _scoped_test_cases(conn, scope_type: str, scope_id: int | None) -> list[dict[str, Any]]:
    if scope_type == "iteration" and scope_id is not None:
        rows = conn.execute("SELECT * FROM test_cases WHERE iteration_id = ? ORDER BY id DESC", (scope_id,)).fetchall()
    elif scope_type == "requirement" and scope_id is not None:
        rows = conn.execute("SELECT * FROM test_cases WHERE requirement_id = ? ORDER BY id DESC", (scope_id,)).fetchall()
    elif scope_type == "bug" and scope_id is not None:
        bug = dict_from_row(conn.execute("SELECT * FROM bugs WHERE id = ?", (scope_id,)).fetchone()) or {}
        rows = conn.execute("SELECT * FROM test_cases WHERE id = ? OR requirement_id = ? ORDER BY id DESC", (bug.get("test_case_id") or 0, bug.get("requirement_id") or 0)).fetchall()
    elif scope_type == "execution_run" and scope_id is not None:
        rows = conn.execute(
            "SELECT * FROM test_cases WHERE title IN (SELECT case_title FROM test_run_results WHERE run_id = ?) ORDER BY id DESC",
            (scope_id,),
        ).fetchall()
    else:
        rows = conn.execute("SELECT * FROM test_cases ORDER BY id DESC").fetchall()
    return dicts_from_rows(rows)


def _scoped_bugs(conn, scope_type: str, scope_id: int | None) -> list[dict[str, Any]]:
    if scope_type == "iteration" and scope_id is not None:
        rows = conn.execute("SELECT * FROM bugs WHERE iteration_id = ? ORDER BY id DESC", (scope_id,)).fetchall()
    elif scope_type == "requirement" and scope_id is not None:
        rows = conn.execute("SELECT * FROM bugs WHERE requirement_id = ? ORDER BY id DESC", (scope_id,)).fetchall()
    elif scope_type == "bug" and scope_id is not None:
        rows = conn.execute("SELECT * FROM bugs WHERE id = ? ORDER BY id DESC", (scope_id,)).fetchall()
    else:
        rows = conn.execute("SELECT * FROM bugs ORDER BY id DESC").fetchall()
    return dicts_from_rows(rows)


def _scoped_automation_runs(conn, scope_type: str, scope_id: int | None) -> list[dict[str, Any]]:
    if scope_type == "automation_run" and scope_id is not None:
        rows = conn.execute("SELECT * FROM automation_runs WHERE id = ? ORDER BY id DESC", (scope_id,)).fetchall()
    else:
        rows = conn.execute("SELECT * FROM automation_runs ORDER BY id DESC LIMIT 8").fetchall()
    return dicts_from_rows(rows)


def _scoped_test_runs(conn, scope_type: str, scope_id: int | None) -> list[dict[str, Any]]:
    if scope_type == "execution_run" and scope_id is not None:
        rows = conn.execute("SELECT * FROM test_runs WHERE id = ? ORDER BY id DESC", (scope_id,)).fetchall()
    else:
        rows = conn.execute("SELECT * FROM test_runs ORDER BY id DESC LIMIT 8").fetchall()
    return dicts_from_rows(rows)


def _scoped_test_results(conn, scope_type: str, scope_id: int | None) -> list[dict[str, Any]]:
    if scope_type == "execution_run" and scope_id is not None:
        rows = conn.execute("SELECT * FROM test_run_results WHERE run_id = ? ORDER BY id DESC", (scope_id,)).fetchall()
    else:
        rows = conn.execute("SELECT * FROM test_run_results ORDER BY id DESC LIMIT 20").fetchall()
    return dicts_from_rows(rows)


def _scoped_regression_runs(conn, scope_type: str, scope_id: int | None) -> list[dict[str, Any]]:
    if scope_type == "bug" and scope_id is not None:
        rows = conn.execute("SELECT * FROM bug_regression_runs WHERE bug_id = ? ORDER BY id DESC", (scope_id,)).fetchall()
    else:
        rows = conn.execute("SELECT * FROM bug_regression_runs ORDER BY id DESC LIMIT 20").fetchall()
    return dicts_from_rows(rows)


def _scoped_attachments(conn, scope_type: str, scope_id: int | None) -> list[dict[str, Any]]:
    if scope_type in {"requirement", "bug", "test_case", "report"} and scope_id is not None:
        rows = conn.execute("SELECT * FROM files WHERE entity_type = ? AND entity_id = ? ORDER BY id DESC", (scope_type, scope_id)).fetchall()
    elif scope_type == "iteration" and scope_id is not None:
        rows = conn.execute(
            """
            SELECT files.*
            FROM files
            LEFT JOIN requirements req ON files.entity_type = 'requirement' AND files.entity_id = req.id
            LEFT JOIN bugs bug ON files.entity_type = 'bug' AND files.entity_id = bug.id
            LEFT JOIN test_cases tc ON files.entity_type = 'test_case' AND files.entity_id = tc.id
            WHERE req.iteration_id = ? OR bug.iteration_id = ? OR tc.iteration_id = ?
            ORDER BY files.id DESC
            """,
            (scope_id, scope_id, scope_id),
        ).fetchall()
    else:
        rows = conn.execute("SELECT * FROM files ORDER BY id DESC").fetchall()
    return _enrich_attachments(dicts_from_rows(rows))


def _enrich_attachments(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    for item in rows:
        try:
            item["ai_suggestions"] = __import__("json").loads(item.get("ai_suggestions_json") or "[]")
        except Exception:
            item["ai_suggestions"] = []
    return rows


def _compact_counts(items: list[dict[str, Any]], field: str) -> str:
    counts: dict[str, int] = {}
    for item in items:
        value = str(item.get(field) or "未设置")
        counts[value] = counts.get(value, 0) + 1
    return "；".join(f"{key} {value}" for key, value in counts.items()) or "暂无数据"


def _status_summary(items: list[dict[str, Any]], field: str, title: str) -> str:
    return f"{title}：{_compact_counts(items, field)}。"


def _run_summary(automation_runs: list[dict[str, Any]], test_runs: list[dict[str, Any]], test_results: list[dict[str, Any]], regression_runs: list[dict[str, Any]]) -> str:
    latest = automation_runs[0] if automation_runs else None
    latest_text = f"最近自动化任务 {latest.get('task_name') or latest.get('schedule_name') or latest.get('id')}，状态 {latest.get('status')}，通过率 {latest.get('pass_rate')}%。" if latest else "暂无自动化运行记录。"
    return f"{latest_text} 执行中心记录 {len(test_runs)} 条，用例结果 {len(test_results)} 条，Bug 回归记录 {len(regression_runs)} 条。"


def _attachment_summary(attachments: list[dict[str, Any]]) -> str:
    if not attachments:
        return "暂无附件证据。建议为关键需求、Bug 和用例上传需求文档、失败日志、接口响应或截图说明。"
    parsed = len([item for item in attachments if item.get("parsed_status") == "已解析"])
    ai_count = len([item for item in attachments if item.get("ai_summary")])
    examples = "；".join(f"{item.get('original_name') or item.get('name')}：{item.get('ai_summary') or item.get('summary') or item.get('parsed_status')}" for item in attachments[:4])
    return f"共 {len(attachments)} 个附件证据，其中 {parsed} 个已解析，{ai_count} 个已有 AI 总结。{examples}"


def _release_advice(risk_level: str, open_bugs: list[dict[str, Any]], pass_rate: int, attachments: list[dict[str, Any]]) -> str:
    if risk_level == "高":
        return "不建议发布。请优先关闭 Critical/High Bug，并补充失败日志、回归记录和附件证据。"
    if pass_rate < 90:
        return "建议暂缓发布。当前通过率偏低，需要补充自动化或手工执行证据。"
    if not attachments:
        return "可以进入发布评审，但建议补充需求文档、测试日志或缺陷截图作为可追溯证据。"
    if open_bugs:
        return "可进入灰度或受控发布评审，但需要明确开放 Bug 的影响范围和回归计划。"
    return "质量风险较低，可以进入发布准入流程。"


def _markdown_evidence(payload: dict[str, Any]) -> list[str]:
    lines = ["## 附件证据", ""]
    attachments = payload["evidence"]["attachments"]
    if not attachments:
        lines.append("暂无附件证据。")
        return lines
    for item in attachments[:12]:
        lines.append(f"- {item.get('category') or '其他证据'}｜{item.get('original_name') or item.get('name')}｜{item.get('parsed_status')}｜{item.get('ai_summary') or item.get('summary') or ''}")
    return lines


def _html_rows(items: list[dict[str, Any]], fields: list[str]) -> str:
    return "\n".join("<tr>" + "".join(f"<td>{html.escape(str(item.get(field) or ''))}</td>" for field in fields) + "</tr>" for item in items)


def _default_report_title(scope_type: str, scope_id: int | None) -> str:
    return f"灵测AI 真实测试报告 - {_scope_label(scope_type, scope_id)}"


def _brand_text(text: str) -> str:
    return (text or "").replace("AI TestFlow", "灵测AI")


def _scope_label(scope_type: str | None, scope_id: int | None) -> str:
    labels = {
        "all": "全部数据",
        "iteration": "指定迭代",
        "requirement": "指定需求",
        "bug": "指定 Bug",
        "automation_run": "自动化执行记录",
        "execution_run": "执行中心记录",
    }
    label = labels.get(scope_type or "all", "全部数据")
    return f"{label} #{scope_id}" if scope_id else label


def _slugify(text: str) -> str:
    slug = re.sub(r"[^a-zA-Z0-9\u4e00-\u9fff]+", "-", text).strip("-")
    return (slug or "test-report")[:60]
