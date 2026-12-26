"""Strict JSON helpers shared by the local gateway and request handler."""

from __future__ import annotations

import json
from typing import Any


class JSONInputError(ValueError):
    """Request JSON is invalid or outside the exact-input policy."""


def _unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise JSONInputError(f"duplicate JSON object key: {key}")
        result[key] = value
    return result


def _reject_float(_: str) -> None:
    raise JSONInputError("JSON floating-point values are not accepted; use exact strings")


def _reject_constant(value: str) -> None:
    raise JSONInputError(f"non-standard JSON constant is forbidden: {value}")


def loads_request(raw: bytes) -> Any:
    """Decode UTF-8 JSON, rejecting duplicate keys, floats, and non-standard constants."""
    try:
        return json.loads(
            raw.decode("utf-8", errors="strict"),
            object_pairs_hook=_unique_object,
            parse_float=_reject_float,
            parse_constant=_reject_constant,
        )
    except JSONInputError:
        raise
    except (UnicodeDecodeError, ValueError, RecursionError) as exc:
        raise JSONInputError(f"invalid UTF-8 JSON request: {exc}") from exc


def canonical_json_bytes(value: Any) -> bytes:
    """Serialize JSON data deterministically without NaN or infinity."""
    try:
        return json.dumps(
            value,
            ensure_ascii=False,
            allow_nan=False,
            sort_keys=True,
            separators=(",", ":"),
        ).encode("utf-8")
    except (TypeError, ValueError, UnicodeEncodeError, RecursionError) as exc:
        raise JSONInputError(f"value is not canonical JSON data: {exc}") from exc
