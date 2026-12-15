"""Structured outputs: ask the model for JSON, validate it against a Pydantic model,
and retry with the validation error if it is wrong.
Works with any LLM (DeepSeek or Claude): you just pass a function  prompt:str -> reply:str."""
import json
import re
from typing import Callable, TypeVar

from pydantic import BaseModel

T = TypeVar("T", bound=BaseModel)


def extract_json(text: str) -> str:
    """Pull the JSON out of a model reply (handles ```json fences and chatty text around it)."""
    text = text.strip()
    fenced = re.search(r"```(?:json)?\s*(.*?)```", text, re.DOTALL)
    if fenced:
        return fenced.group(1).strip()
    start, end = text.find("{"), text.rfind("}")
    if start != -1 and end > start:
        return text[start : end + 1]
    return text


def parse_structured(text: str, model: type[T]) -> T:
    """Parse + validate. Raises ValueError (pydantic's ValidationError is a ValueError)."""
    return model.model_validate_json(extract_json(text))


def generate_structured(call_llm: Callable[[str], str], prompt: str, model: type[T], retries: int = 2) -> T:
    schema = json.dumps(model.model_json_schema())
    base = f"{prompt}\n\nRespond with ONLY valid JSON matching this JSON Schema:\n{schema}"
    last_error: str | None = None
    for _ in range(retries + 1):
        full = base if last_error is None else (
            f"{base}\n\nYour previous reply was invalid: {last_error}\nReturn corrected JSON only."
        )
        raw = call_llm(full)
        try:
            return parse_structured(raw, model)
        except ValueError as e:
            last_error = str(e)[:500]
    raise RuntimeError(
        f"Model failed to return valid {model.__name__} after {retries + 1} attempts: {last_error}"
    )