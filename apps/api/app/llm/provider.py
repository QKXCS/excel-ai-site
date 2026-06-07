from __future__ import annotations

import json
import os
import urllib.request
from typing import Any


def has_openai_config() -> bool:
    return bool(os.getenv("OPENAI_API_KEY") and os.getenv("OPENAI_MODEL"))


def call_openai_response(messages: list[dict[str, str]], context: dict[str, Any]) -> str | None:
    api_key = os.getenv("OPENAI_API_KEY")
    model = os.getenv("OPENAI_MODEL")
    if not api_key or not model:
        return None

    system = (
        "你是一个 Excel 数据分析助手。你只能给出数据处理建议、澄清问题和可执行的分析思路。"
        "不要编造不存在的字段。优先基于文件 schema、预览数据和执行结果回答。"
        "如果需求不明确，先追问一个最关键的问题。"
    )
    input_text = json.dumps(
        {
            "system": system,
            "context": context,
            "messages": messages,
        },
        ensure_ascii=False,
    )
    payload = json.dumps({"model": model, "input": input_text}).encode("utf-8")
    request = urllib.request.Request(
        "https://api.openai.com/v1/responses",
        data=payload,
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            data = json.loads(response.read().decode("utf-8"))
    except Exception:
        return None

    if isinstance(data.get("output_text"), str):
        return data["output_text"]

    texts: list[str] = []
    for item in data.get("output", []):
        for content in item.get("content", []):
            if content.get("type") in {"output_text", "text"} and content.get("text"):
                texts.append(content["text"])
    return "\n".join(texts).strip() or None
