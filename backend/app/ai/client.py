import hashlib
import json
import logging
import os
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI

load_dotenv(Path(__file__).resolve().parents[3] / ".env")

DEFAULT_MODEL = os.getenv("DEEPSEEK_MODEL", "deepseek-flash")
log = logging.getLogger("uvicorn.error")

# Token saving 1: the same question to the same sources is answered from memory, not DeepSeek.
_cache: dict[str, str] = {}
MAX_CACHE = 300


def log_usage(usage) -> None:
    """Print how many tokens a call used, so you can see what each feature costs."""
    if usage is None:
        return
    cached = getattr(usage, "prompt_cache_hit_tokens", 0) or 0
    log.info(
        "DeepSeek tokens: %s in (%s cached), %s out",
        usage.prompt_tokens, cached, usage.completion_tokens,
    )


def get_client() -> OpenAI:
    key = os.getenv("DEEPSEEK_API_KEY")
    if not key or key == "your_deepseek_key_here":
        raise RuntimeError("DEEPSEEK_API_KEY is not set")
    return OpenAI(api_key=key, base_url="https://api.deepseek.com")


def chat(messages, *, model=None, temperature=0.0, json_mode=False,
         thinking=False, max_tokens=1500):
    key = hashlib.sha256(json.dumps([messages, model, json_mode, max_tokens]).encode()).hexdigest()
    if key in _cache:
        return _cache[key]
    kwargs = {"max_tokens": max_tokens}
    if json_mode:
        kwargs["response_format"] = {"type": "json_object"}
    if not thinking:
        kwargs["temperature"] = temperature
    response = get_client().chat.completions.create(
        model=model or DEFAULT_MODEL,
        messages=messages,
        extra_body={"thinking": {"type": "enabled" if thinking else "disabled"}},
        **kwargs,
    )
    log_usage(response.usage)
    reply = response.choices[0].message.content
    if len(_cache) >= MAX_CACHE:
        _cache.pop(next(iter(_cache)))  # forget the oldest answer
    _cache[key] = reply
    return reply


def has_api_key() -> bool:
    key = os.getenv("DEEPSEEK_API_KEY")
    return bool(key) and key != "your_deepseek_key_here"


def chat_with_tools(messages, tools, *, model=None, max_tokens=1500):
    """One tool-calling step. Returns the assistant message (it may contain tool_calls)."""
    response = get_client().chat.completions.create(
        model=model or DEFAULT_MODEL,
        messages=messages,
        tools=tools,
        temperature=0.0,
        max_tokens=max_tokens,
        extra_body={"thinking": {"type": "disabled"}},
    )
    log_usage(response.usage)
    return response.choices[0].message
