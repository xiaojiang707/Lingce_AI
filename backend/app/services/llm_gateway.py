# 用途：封装 OpenAI 兼容大模型调用、超时和本地回退逻辑。
# 命名原因：llm_gateway 表示大模型统一网关，gateway 强调对外部模型的适配入口。
from __future__ import annotations

import os
import base64
import hashlib
import hmac
import json
import time
from dataclasses import dataclass

import httpx


DEFAULT_PROVIDER = "qwen"
DEFAULT_BASE_URL = "https://dashscope.aliyuncs.com/compatible-mode/v1"
DEFAULT_MODEL = "qwen-plus"
DEFAULT_TIMEOUT = 30


@dataclass
class LLMResult:
    content: str
    provider: str
    model: str
    mode: str
    fallback_reason: str = ""


def invoke_chat(system_prompt: str, user_prompt: str, *, temperature: float = 0.2) -> LLMResult:
    provider = os.getenv("AI_PROVIDER", DEFAULT_PROVIDER).strip() or DEFAULT_PROVIDER
    base_url = (os.getenv("AI_BASE_URL", DEFAULT_BASE_URL).strip() or DEFAULT_BASE_URL).rstrip("/")
    model = os.getenv("AI_MODEL", DEFAULT_MODEL).strip() or DEFAULT_MODEL
    api_key = os.getenv("AI_API_KEY", "").strip()
    timeout = _int_env("AI_TIMEOUT_SECONDS", DEFAULT_TIMEOUT)
    fallback_enabled = os.getenv("AI_FALLBACK_TO_MOCK", "true").strip().lower() != "false"

    if not api_key:
        if fallback_enabled:
            return LLMResult("", provider, model, "mock", "AI_API_KEY 未配置")
        raise RuntimeError("AI_API_KEY 未配置")

    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        "temperature": temperature,
    }
    try:
        with httpx.Client(timeout=timeout) as client:
            response = client.post(
                f"{base_url}/chat/completions",
                headers={"Authorization": f"Bearer {_auth_token(provider, api_key)}", "Content-Type": "application/json"},
                json=payload,
            )
            response.raise_for_status()
            data = response.json()
            content = data["choices"][0]["message"]["content"]
            if not content:
                raise RuntimeError("模型返回内容为空")
            return LLMResult(content.strip(), provider, model, "live")
    except Exception as exc:
        if fallback_enabled:
            return LLMResult("", provider, model, "mock", f"真实模型调用失败：{exc}")
        raise


def _int_env(name: str, default: int) -> int:
    try:
        return int(os.getenv(name, str(default)))
    except ValueError:
        return default


def _auth_token(provider: str, api_key: str) -> str:
    if provider.lower() == "zhipu" and "." in api_key:
        return _zhipu_jwt(api_key)
    return api_key


def _zhipu_jwt(api_key: str, exp_seconds: int = 3600) -> str:
    key_id, secret = api_key.split(".", 1)
    timestamp = int(time.time() * 1000)
    header = {"alg": "HS256", "sign_type": "SIGN"}
    payload = {
        "api_key": key_id,
        "exp": timestamp + exp_seconds * 1000,
        "timestamp": timestamp,
    }
    signing_input = f"{_b64_json(header)}.{_b64_json(payload)}"
    signature = hmac.new(secret.encode("utf-8"), signing_input.encode("utf-8"), hashlib.sha256).digest()
    return f"{signing_input}.{_b64_bytes(signature)}"


def _b64_json(data: dict) -> str:
    return _b64_bytes(json.dumps(data, separators=(",", ":"), ensure_ascii=False).encode("utf-8"))


def _b64_bytes(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).decode("utf-8").rstrip("=")
