from __future__ import annotations
import json
import re
from typing import Any

def _strip_code_fence(text: str) -> str:
    fence = re.search(r"```(?:json)?\s*([\s\S]*?)```", text, re.IGNORECASE)
    if fence:
        return fence.group(1).strip()
    return text.strip()


def _repair_common_json_issues(text: str) -> str:
    repaired = text.strip()
    repaired = (
        repaired.replace("\u201c", '"')
        .replace("\u201d", '"')
        .replace("\u2018", "'")
        .replace("\u2019", "'")
    )
    repaired = re.sub(r",\s*([\]}])", r"\1", repaired)
    repaired = re.sub(r"(?<=\{|,)\s*'([^'\\]*)'\s*:", r' "\1":', repaired)
    repaired = re.sub(r":\s*'([^'\\]*)'\s*(?=,|\}|\])", r': "\1"', repaired)
    return repaired


def _unwrap_list(data: Any) -> list[dict]:
    if isinstance(data, list):
        return [item for item in data if isinstance(item, dict)]

    if not isinstance(data, dict):
        return []

    for key in (
        "flashcards",
        "cards",
        "items",
        "data",
        "questions",
        "quiz",
        "results",
        "output",
        "sections",
    ):
        value = data.get(key)
        if isinstance(value, list):
            return [item for item in value if isinstance(item, dict)]

    if any(k in data for k in ("front", "back", "question", "options")):
        return [data]

    for value in data.values():
        if isinstance(value, list) and value and isinstance(value[0], dict):
            return [item for item in value if isinstance(item, dict)]

    return []


def _try_load(text: str) -> Any | None:
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        repaired = _repair_common_json_issues(text)
        try:
            return json.loads(repaired)
        except json.JSONDecodeError:
            return None


def extract_json_array(raw: str) -> list[dict]:
    text = _strip_code_fence(raw or "")
    if not text:
        return []

    data = _try_load(text)
    if data is not None:
        return _unwrap_list(data)

    for pattern in (r"\[[\s\S]*\]", r"\{[\s\S]*\}"):
        match = re.search(pattern, text)
        if not match:
            continue
        data = _try_load(match.group(0))
        if data is not None:
            result = _unwrap_list(data)
            if result:
                return result

    start = text.find("[")
    if start >= 0:
        chunk = text[start:]
        last_brace = chunk.rfind("}")
        if last_brace > 0:
            truncated = chunk[: last_brace + 1] + "]"
            data = _try_load(truncated)
            if data is not None:
                return _unwrap_list(data)

    return []
