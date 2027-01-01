"""Deterministic JSON serialization for the Phase 4 IR."""

from __future__ import annotations

import json

from shsb.ir.diagnostics import Severity
from shsb.ir.model import IRModule
from shsb.ir.validator import IRValidator


class IRSerializationError(ValueError):
    pass


class IRSerializer:
    def __init__(self, validator: IRValidator | None = None) -> None:
        self.validator = validator or IRValidator()

    def dumps(self, module: IRModule) -> str:
        errors = [
            item for item in self.validator.validate(module) if item.severity is Severity.ERROR
        ]
        if errors:
            raise IRSerializationError(
                "Cannot serialize invalid IR: " + "; ".join(item.message for item in errors)
            )
        return (
            json.dumps(
                module.to_dict(),
                ensure_ascii=False,
                sort_keys=True,
                indent=2,
                allow_nan=False,
            )
            + "\n"
        )

    def loads(self, source: str) -> IRModule:
        try:
            payload = json.loads(source)
        except json.JSONDecodeError as error:
            raise IRSerializationError(f"Invalid IR JSON: {error}") from error
        if not isinstance(payload, dict):
            raise IRSerializationError("IR document must be a JSON object")
        if payload.get("ir_version") != 1:
            raise IRSerializationError(f"Unsupported IR version: {payload.get('ir_version')!r}")
        try:
            module = IRModule.from_dict(payload)
        except (KeyError, TypeError, ValueError) as error:
            raise IRSerializationError(f"Invalid IR document: {error}") from error
        errors = [
            item for item in self.validator.validate(module) if item.severity is Severity.ERROR
        ]
        if errors:
            raise IRSerializationError(
                "Invalid IR structure: " + "; ".join(item.message for item in errors)
            )
        return module
