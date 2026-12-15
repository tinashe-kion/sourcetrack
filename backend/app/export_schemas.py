"""Writes the JSON Schemas to <repo>/docs/schemas/.   Run from backend/:  python -m app.export_schemas"""
import json
import pathlib

from .ai_schemas import Answer, Citation, Finding, QueryRequest, Summary
from .schemas import ChunkOut, DocumentOut

OUT_DIR = pathlib.Path(__file__).resolve().parents[2] / "docs" / "schemas"


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for model in (Citation, Answer, Finding, Summary, QueryRequest, DocumentOut, ChunkOut):
        path = OUT_DIR / f"{model.__name__}.json"
        path.write_text(json.dumps(model.model_json_schema(), indent=2) + "\n")
        print("wrote", path)


if __name__ == "__main__":
    main()