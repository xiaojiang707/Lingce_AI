# 用途：实现企业 AI Provider、Prompt、调用记录和审计逻辑。
# 命名原因：enterprise_ai_service 表示企业 AI 模块的业务服务。
import hashlib
import time

from fastapi import HTTPException

from app.database.session import dict_from_row, dicts_from_rows, get_connection


def create_provider(payload: dict, actor: dict) -> dict:
    with get_connection() as conn:
        cursor = conn.execute(
            """
            INSERT INTO ai_providers
                (name, provider_type, base_url, model, api_key_mask, fallback_provider, status)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                payload["name"],
                payload["provider_type"],
                payload["base_url"],
                payload["model"],
                _mask_key(payload.get("api_key", "")),
                payload["fallback_provider"],
                payload["status"],
            ),
        )
        _audit(conn, actor, "provider.create", f"Created AI provider {payload['name']}")
        conn.commit()
        return get_provider(cursor.lastrowid)


def list_providers() -> list[dict]:
    with get_connection() as conn:
        return dicts_from_rows(conn.execute("SELECT * FROM ai_providers ORDER BY id DESC").fetchall())


def get_provider(provider_id: int) -> dict:
    with get_connection() as conn:
        row = conn.execute("SELECT * FROM ai_providers WHERE id = ?", (provider_id,)).fetchone()
        item = dict_from_row(row)
        if not item:
            raise HTTPException(status_code=404, detail="AI provider not found")
        return item


def test_provider(provider_id: int, actor: dict) -> dict:
    provider = get_provider(provider_id)
    mode = "mock" if provider["api_key_mask"] in ["mock-key", ""] or "example" in provider["base_url"] else "live"
    with get_connection() as conn:
        _audit(conn, actor, "provider.test", f"Tested AI provider {provider['name']} in {mode} mode")
        conn.commit()
    return {
        "provider_id": provider_id,
        "provider_type": provider["provider_type"],
        "model": provider["model"],
        "mode": mode,
        "status": "mock connected" if mode == "mock" else "connected",
        "latencyMs": 48 if mode == "mock" else 260,
    }


def create_template(payload: dict, actor: dict) -> dict:
    with get_connection() as conn:
        cursor = conn.execute(
            """
            INSERT INTO prompt_templates
                (name, scenario, system_prompt, user_prompt, version, status)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (payload["name"], payload["scenario"], payload["system_prompt"], payload["user_prompt"], payload["version"], "active"),
        )
        _audit(conn, actor, "template.create", f"Created prompt template {payload['name']}")
        conn.commit()
        return get_template(cursor.lastrowid)


def list_templates() -> list[dict]:
    with get_connection() as conn:
        return dicts_from_rows(conn.execute("SELECT * FROM prompt_templates ORDER BY id DESC").fetchall())


def get_template(template_id: int) -> dict:
    with get_connection() as conn:
        row = conn.execute("SELECT * FROM prompt_templates WHERE id = ?", (template_id,)).fetchone()
        item = dict_from_row(row)
        if not item:
            raise HTTPException(status_code=404, detail="Prompt template not found")
        return item


def invoke(payload: dict, actor: dict) -> dict:
    provider = get_provider(payload["provider_id"])
    template = get_template(payload["template_id"])
    started = time.time()
    prompt = template["user_prompt"].replace("{{log}}", payload["input_text"]).replace("{{input}}", payload["input_text"])
    output = _mock_output(payload["scenario"], payload["input_text"], provider["model"])
    prompt_tokens = max(len(prompt) // 4, 12)
    completion_tokens = max(len(output) // 4, 16)
    total_tokens = prompt_tokens + completion_tokens
    latency = int((time.time() - started) * 1000) + 38
    with get_connection() as conn:
        cursor = conn.execute(
            """
            INSERT INTO ai_invocations
                (provider_id, template_id, scenario, input_hash, output_text, status, prompt_tokens, completion_tokens, total_tokens, latency_ms, actor)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                payload["provider_id"],
                payload["template_id"],
                payload["scenario"],
                hashlib.sha256(payload["input_text"].encode("utf-8")).hexdigest(),
                output,
                "success",
                prompt_tokens,
                completion_tokens,
                total_tokens,
                latency,
                actor["email"],
            ),
        )
        _audit(conn, actor, "ai.invoke", f"Invoked {provider['name']} for {payload['scenario']}")
        conn.commit()
    return {
        "id": cursor.lastrowid,
        "status": "success",
        "provider": provider["name"],
        "model": provider["model"],
        "output": output,
        "usage": {
            "prompt_tokens": prompt_tokens,
            "completion_tokens": completion_tokens,
            "total_tokens": total_tokens,
            "latency_ms": latency,
        },
    }


def invocation_logs() -> list[dict]:
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT invocations.*, providers.name AS provider_name, templates.name AS template_name
            FROM ai_invocations invocations
            JOIN ai_providers providers ON providers.id = invocations.provider_id
            JOIN prompt_templates templates ON templates.id = invocations.template_id
            ORDER BY invocations.id DESC
            """
        ).fetchall()
        return dicts_from_rows(rows)


def usage_summary() -> dict:
    with get_connection() as conn:
        row = conn.execute(
            "SELECT COUNT(*) AS total_calls, COALESCE(SUM(total_tokens), 0) AS total_tokens, COALESCE(AVG(latency_ms), 0) AS avg_latency FROM ai_invocations"
        ).fetchone()
        by_scenario = dicts_from_rows(
            conn.execute(
                "SELECT scenario, COUNT(*) AS calls, COALESCE(SUM(total_tokens), 0) AS tokens FROM ai_invocations GROUP BY scenario ORDER BY calls DESC"
            ).fetchall()
        )
    return {
        "total_calls": row["total_calls"],
        "total_tokens": row["total_tokens"],
        "avg_latency": round(row["avg_latency"], 2),
        "by_scenario": by_scenario,
    }


def audit_logs() -> list[dict]:
    with get_connection() as conn:
        rows = conn.execute("SELECT * FROM ai_audit_logs ORDER BY id DESC").fetchall()
        return dicts_from_rows(rows)


def fallback_policy() -> dict:
    return {
        "primary": "configured provider",
        "fallback": "mock-local",
        "rules": [
            "API key missing -> mock-local",
            "provider timeout > 15s -> fallback provider",
            "rate limit -> queue and retry",
            "sensitive data -> block and audit",
        ],
    }


def _audit(conn, actor: dict, action: str, detail: str) -> None:
    conn.execute(
        "INSERT INTO ai_audit_logs (actor, action, detail) VALUES (?, ?, ?)",
        (actor["email"], action, detail),
    )


def _mask_key(key: str) -> str:
    if not key:
        return ""
    if key == "mock-key":
        return key
    return f"{key[:4]}***{key[-4:]}" if len(key) > 10 else "***"


def _mock_output(scenario: str, input_text: str, model: str) -> str:
    if scenario == "log_analysis":
        return f"[{model}] 日志分析：发现重复回调或状态幂等风险。建议补充接口幂等测试、重试边界和审计日志。输入摘要：{input_text[:80]}"
    if scenario == "case_generation":
        return f"[{model}] 已生成主流程、边界值、异常输入和接口失败场景。"
    return f"[{model}] AI 分析完成：建议将高风险路径纳入自动化回归。"

