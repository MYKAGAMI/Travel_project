import logging
from typing import Optional

from openai import AsyncOpenAI, OpenAI

from app.config import get_settings

logger = logging.getLogger(__name__)


def get_openai_client() -> OpenAI:
    """Return a sync DeepSeek client (OpenAI-compatible API)."""
    settings = get_settings()
    client, _ = _build_clients(settings=settings, async_client=False)
    return client


async def chat_travel_planner(prompt: str) -> str:
    """
    Call DeepSeek (OpenAI-compatible) chat completion with a Japan rail planner prompt.
    Returns the text content; raises RuntimeError on failure.
    """
    settings = get_settings()
    client, model_name = _build_clients(settings=settings, async_client=True)
    try:
        resp = await client.chat.completions.create(
            model=model_name,
            messages=[
                {
                    "role": "system",
                    "content": "你是一名熟悉日本、以电车出行为主的旅行规划助手。输出结构化 JSON，字段符合 TravelPlanResponse。",
                },
                {"role": "user", "content": prompt},
            ],
            temperature=0.4,
            response_format={"type": "json_object"},
        )
        if not resp.choices:
            raise RuntimeError("LLM 返回为空")
        content: Optional[str] = resp.choices[0].message.content
        if not content:
            raise RuntimeError("LLM 返回内容为空")
        logger.debug("LLM raw output (truncated): %s", content[:400])
        return content
    except Exception as exc:  # noqa: BLE001
        logger.error("调用 LLM 出错: %s", exc)
        raise RuntimeError(f"调用 LLM 出错: {exc}") from exc


def _build_clients(settings, async_client: bool = True):
    """
    Return (client, model_name) for DeepSeek using OpenAI-compatible SDK.
    """
    base_url = settings.deepseek_base_url or "https://api.deepseek.com/v1"
    model_name = settings.deepseek_model or "deepseek-chat"
    if async_client:
        return AsyncOpenAI(api_key=settings.deepseek_api_key, base_url=base_url), model_name
    return OpenAI(api_key=settings.deepseek_api_key, base_url=base_url), model_name
