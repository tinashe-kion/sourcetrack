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


def _shape(node: dict, defs: dict):
    """Turn one JSON Schema node into a tiny example, e.g. {"score": "int"}."""
    if "$ref" in node:
        return _shape(defs[node["$ref"].split("/")[-1]], defs)
    if "anyOf" in node:  # Optional fields: show the non-null type and add "|null"
        options = [o for o in node["anyOf"] if o.get("type") != "null"]
        inner = _shape(options[0], defs) if options else "null"
        return f"{inner}|null" if isinstance(inner, str) else inner
    if "enum" in node:
        return "|".join(str(v) for v in node["enum"])
    if node.get("type") == "object":
        return {k: _shape(v, defs) for k, v in node.get("properties", {}).items()}
    if node.get("type") == "array":
        return [_shape(node.get("items", {}), defs)]
    return {"integer": "int", "number": "float", "boolean": "bool"}.get(node.get("type"), "str")


def compact_shape(model: type[BaseModel]) -> str:
    """A short example of the JSON we want. Much fewer tokens than the full JSON Schema."""
    schema = model.model_json_schema()
    return json.dumps(_shape(schema, schema.get("$defs", {})), separators=(",", ":"))


def generate_structured(call_llm: Callable[[str], str], prompt: str, model: type[T], retries: int = 1) -> T:
    # Token saving: a compact example shape instead of the full JSON Schema, and one retry only.
    base = f"{prompt}\n\nReply with ONLY JSON in this shape:\n{compact_shape(model)}"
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