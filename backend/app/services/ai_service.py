# 用途：实现 AI 分析、生成、聊天和报告摘要的业务逻辑。
# 命名原因：ai_service 表示 AI 模块的业务服务，后缀 service 区分路由层。
from __future__ import annotations

from app.schemas.ai import AIResponse
from app.services.llm_gateway import LLMResult, invoke_chat


SYSTEM_PROMPT = """你是 灵测AI 的资深测试专家。
请用中文回答，内容要适合测试工程师直接落地。
输出必须是 Markdown，不要编造无法验证的事实。
如果生成测试用例，覆盖功能、边界、异常、接口、安全、兼容性场景。
"""


def requirement_analysis(text: str) -> AIResponse:
    return _real_or_mock(
        "AI 需求分析",
        "分析下面需求的测试点、风险和验收建议。",
        text,
        _mock_requirement_analysis(text),
    )


def generate_cases(text: str) -> AIResponse:
    return _real_or_mock(
        "AI 测试用例生成",
        "根据下面需求或已有用例信息，生成可执行的测试用例建议。请用 Markdown 表格输出。",
        text,
        _mock_generate_cases(text),
    )


def bug_analysis(text: str) -> AIResponse:
    return _real_or_mock(
        "AI Bug 风险分析",
        "分析下面 Bug 的可能原因、影响范围、复现建议、回归建议和发布风险。",
        text,
        _mock_bug_analysis(text),
    )


def daily_report() -> AIResponse:
    return _real_or_mock(
        "AI 测试日报",
        "生成一份适合个人测试平台使用的今日测试日报，包含执行概览、风险、明日重点。",
        "请基于 灵测AI 当前测试工作流生成日报模板。",
        _mock_daily_report(),
    )


def chat_reply(message: str) -> AIResponse:
    return _real_or_mock(
        "AI 测试助手",
        "回答用户的测试工程问题，并给出可执行建议。",
        message,
        _mock_chat_reply(message),
    )


def requirement_quality(text: str) -> AIResponse:
    return _real_or_mock(
        "AI 需求质量评分",
        "对下面需求做质量评分，指出缺失验收点、风险模块和补充建议。",
        text,
        _mock_requirement_quality(text),
    )


def release_risk(text: str) -> AIResponse:
    return _real_or_mock(
        "AI 发布风险分析",
        "分析下面迭代上下文的发布风险，给出是否建议发布和阻塞项。",
        text,
        _mock_release_risk(text),
    )


def _real_or_mock(title: str, task: str, text: str, fallback: AIResponse) -> AIResponse:
    result = invoke_chat(
        SYSTEM_PROMPT,
        f"{task}\n\n输入内容：\n{text or '暂无输入'}\n\n请输出：摘要、建议清单、详细 Markdown。",
    )
    if result.mode == "live":
        return _from_live(title, result)
    return _with_gateway_meta(fallback, result)


def _from_live(title: str, result: LLMResult) -> AIResponse:
    markdown = result.content
    summary = _summary_from_markdown(markdown)
    suggestions = _suggestions_from_markdown(markdown)
    return AIResponse(
        title=title,
        summary=summary,
        suggestions=suggestions,
        markdown=markdown,
        provider=result.provider,
        model=result.model,
        mode=result.mode,
        fallback_reason=result.fallback_reason,
    )


def _with_gateway_meta(response: AIResponse, result: LLMResult) -> AIResponse:
    return response.model_copy(
        update={
            "provider": result.provider or response.provider,
            "model": result.model or response.model,
            "mode": result.mode,
            "fallback_reason": result.fallback_reason,
        }
    )


def _summary_from_markdown(markdown: str) -> str:
    for line in markdown.splitlines():
        clean = line.strip().lstrip("#").strip()
        if clean and not clean.startswith("|") and not clean.startswith("---"):
            return clean[:160]
    return markdown[:160] or "真实模型已完成分析。"


def _suggestions_from_markdown(markdown: str) -> list[str]:
    suggestions = []
    for line in markdown.splitlines():
        clean = line.strip()
        if clean.startswith(("- ", "* ")):
            suggestions.append(clean[2:].strip())
        elif len(clean) > 2 and clean[0].isdigit() and clean[1] in {".", "、"}:
            suggestions.append(clean[2:].strip())
        if len(suggestions) >= 3:
            break
    return suggestions or ["查看下方 Markdown 结果", "将高风险场景沉淀为用例", "把关键路径加入自动化回归"]


def _mock_requirement_analysis(text: str) -> AIResponse:
    return AIResponse(
        title="AI 需求分析",
        summary="该需求需要覆盖主流程、权限边界、异常输入、弱网重试和可观测性验证。",
        suggestions=["拆解核心业务路径，优先保障 P0 链路。", "补充空值、超长、重复提交和并发场景。", "加入日志、埋点和失败兜底验证。"],
        markdown=f"### 需求测试点\n\n针对 `{_preview(text)}`，建议覆盖：\n\n- 正向主流程\n- 权限与数据隔离\n- 异常输入与接口失败\n- 性能与稳定性观察\n- AI 输出可解释性",
    )


def _mock_generate_cases(text: str) -> AIResponse:
    return AIResponse(
        title="AI 测试用例生成",
        summary="已生成功能、边界、异常、接口、安全和兼容性场景建议。",
        suggestions=["功能场景：验证用户在正常条件下完成核心操作。", "边界场景：验证空值、超长、特殊字符和重复提交。", "接口场景：覆盖 401、403、500、超时和重试。"],
        markdown=f"""### 推荐测试用例

输入摘要：`{_preview(text)}`

| 类型 | 步骤 | 预期 |
| --- | --- | --- |
| 功能 | 输入合法数据并提交 | 操作成功且状态更新 |
| 边界 | 输入空值、超长值、特殊字符 | 返回清晰错误提示 |
| 异常接口 | 模拟超时和 5xx | 展示兜底提示并记录日志 |
| 安全 | 使用越权账号访问 | 拒绝访问并产生审计记录 |
| 兼容性 | 在不同浏览器或分辨率执行 | 页面布局稳定且核心流程可用 |
""",
    )


def _mock_bug_analysis(text: str) -> AIResponse:
    return AIResponse(
        title="AI Bug 风险分析",
        summary="该 Bug 可能影响核心链路稳定性，建议优先确认复现条件和影响范围。",
        suggestions=["固化最小复现步骤，并保留请求响应日志。", "检查最近发布、配置变更和第三方依赖波动。", "补充回归用例并纳入自动化冒烟。"],
        markdown=f"### Bug 分析\n\n**输入摘要**：`{_preview(text, 120)}`\n\n**可能原因**：状态同步异常、接口幂等不足、前端缓存未刷新或权限上下文丢失。\n\n**回归建议**：补充自动化回归用例，覆盖修复版本和重新打开路径。",
    )


def _mock_daily_report() -> AIResponse:
    return AIResponse(
        title="AI 测试日报",
        summary="今日执行任务 12 个，通过率 94%，新增 Bug 3 个，阻塞风险 1 个。",
        suggestions=["明日优先回归 Critical Bug。", "补充 AI 引用来源为空的边界场景。", "将稳定用例纳入自动化冒烟集。"],
        markdown="### 今日测试日报\n\n- 执行用例：128\n- 通过率：94%\n- 新增 Bug：3\n- 高风险模块：AI Chat\n\n> AI 建议：阻塞问题关闭前不建议进入灰度。",
    )


def _mock_chat_reply(message: str) -> AIResponse:
    return AIResponse(
        title="AI 测试助手",
        summary="我已根据你的问题生成测试分析建议。",
        suggestions=["先确认业务目标和风险等级。", "再生成测试点、测试用例和接口验证清单。", "最后把 P0/P1 场景沉淀为自动化任务。"],
        markdown=f"""你提到：**{message}**

建议按下面结构推进：

1. 明确主链路和失败分支。
2. 输出功能、接口、兼容性和安全测试点。
3. 将 P0/P1 场景沉淀为自动化任务。

```gherkin
Given 用户处于目标业务状态
When 执行关键操作
Then 系统返回稳定、可解释、可追踪的结果
```
""",
    )


def _mock_requirement_quality(text: str) -> AIResponse:
    return AIResponse(
        title="AI 需求质量评分",
        summary="需求质量评分 86/100，主流程清晰，但验收标准和异常场景仍可补强。",
        suggestions=["补充低置信度兜底验收。", "明确引用来源为空时的失败展示。", "增加权限和审计检查。"],
        markdown=f"### 需求质量分析\n\n针对 `{_preview(text)}`：\n\n- 完整性：良好，已有业务目标和用户价值\n- 可测试性：需要补充边界条件和验收数据\n- 风险点：AI 输出解释性、权限隔离、异常恢复\n- 建议：开发前完成验收标准评审，并自动生成关联用例",
    )


def _mock_release_risk(text: str) -> AIResponse:
    return AIResponse(
        title="AI 发布风险分析",
        summary="当前发布风险为中高，建议关闭 Critical Bug 后再进入灰度。",
        suggestions=["阻塞 Critical 缺陷。", "补充回归用例。", "发布前执行核心冒烟集。"],
        markdown=f"### 发布风险\n\n上下文：`{_preview(text, 80)}`\n\n| 维度 | 判断 |\n| --- | --- |\n| 需求完成度 | 基本可控 |\n| 用例评审 | 需要补齐高风险场景 |\n| 缺陷风险 | Critical 未关闭时不建议发布 |\n| 自动化 | 建议执行 API 冒烟和回归套件 |",
    )


def _preview(text: str, limit: int = 60) -> str:
    clean = (text or "").replace("\n", " ").strip()
    return clean[:limit] if clean else "当前输入"
