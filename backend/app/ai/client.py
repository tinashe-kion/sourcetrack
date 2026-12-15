import os
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI

load_dotenv(Path(__file__).resolve().parents[3] / ".env")

DEFAULT_MODEL = os.getenv("DEEPSEEK_MODEL", "deepseek-flash")


def get_client() -> OpenAI:
    key = os.getenv("DEEPSEEK_API_KEY")
    if not key or key == "your_deepseek_key_here":
        raise RuntimeError("DEEPSEEK_API_KEY is not set")
    return OpenAI(api_key=key, base_url="https://api.deepseek.com")


def chat(messages, *, model=None, temperature=0.0, json_mode=False,
         thinking=False, max_tokens=1500):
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
    return response.choices[0].message.content