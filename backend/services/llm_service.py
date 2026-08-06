"""LLM 统一调用服务"""
from typing import Optional

import litellm

from config import settings

# 关闭 litellm 的遥测
litellm.telemetry = False


def _build_model_name() -> str:
    """根据 provider 构建 litellm 模型标识"""
    provider = settings.llm.provider
    model = settings.llm.model

    if provider == "ollama":
        return f"ollama/{model}"
    elif provider == "openai":
        return model
    elif provider == "custom":
        return f"openai/{model}"  # 使用 openai 兼容模式
    return model


def _is_deepseek() -> bool:
    """判断当前是否使用 DeepSeek 接口"""
    model = settings.llm.model.lower()
    base_url = (settings.llm.base_url or "").lower()
    return "deepseek" in model or "deepseek.com" in base_url


async def chat_completion(
    messages: list[dict],
    temperature: Optional[float] = None,
    max_tokens: Optional[int] = None,
) -> str:
    """
    统一 LLM 调用接口

    Args:
        messages: OpenAI 格式的消息列表 [{"role": "system", "content": "..."}]
        temperature: 温度参数，None 则使用配置默认值
        max_tokens: 最大 token 数，None 则使用配置默认值

    Returns:
        LLM 生成的文本内容
    """
    model = _build_model_name()
    temp = temperature if temperature is not None else settings.llm.temperature
    tokens = max_tokens if max_tokens is not None else settings.llm.max_tokens

    kwargs = {
        "model": model,
        "messages": messages,
        "temperature": temp,
        "max_tokens": tokens,
    }

    # 设置 API Key
    if settings.llm.api_key:
        kwargs["api_key"] = settings.llm.api_key

    # 设置自定义 base_url
    if settings.llm.base_url:
        kwargs["api_base"] = settings.llm.base_url

    # DeepSeek V4 默认开启思考模式，思考内容（reasoning_content）会占用
    # max_tokens 预算。当思考过长时，最终正文（content）会被截断为空，
    # 触发"AI 连续多次返回空内容"。文章/题目生成为创作类任务，关闭思考
    # 模式既避免 token 被耗尽，也避免思考模式破坏严格 JSON 输出。
    if _is_deepseek():
        kwargs["extra_body"] = {"thinking": {"type": "disabled"}}

    response = await litellm.acompletion(**kwargs)
    return response.choices[0].message.content
