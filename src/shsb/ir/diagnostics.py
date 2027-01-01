"""Stable, serializable diagnostics shared by semantic analysis and IR validation."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum


class Severity(StrEnum):
    ERROR = "error"
    WARNING = "warning"
    INFO = "info"


class DiagnosticCode(StrEnum):
    GRAPH_INVALID = "SHSB-GRAPH-001"
    NODE_TYPE_MISSING = "SHSB-NODE-001"
    NODE_DEFINITION_UNKNOWN = "SHSB-NODE-002"
    NODE_DEFINITION_VERSION_UNSUPPORTED = "SHSB-NODE-003"
    NODE_PIN_CONTRACT_MISMATCH = "SHSB-NODE-004"
    NODE_CONFIG_INVALID = "SHSB-NODE-005"
    ENTRY_POINT_COUNT = "SHSB-FLOW-001"
    TERMINATOR_MISSING = "SHSB-FLOW-002"
    EXECUTION_FAN_IN = "SHSB-FLOW-003"
    EXECUTION_FAN_OUT = "SHSB-FLOW-004"
    EXECUTION_CYCLE = "SHSB-FLOW-005"
    DATA_FAN_IN = "SHSB-DATA-001"
    DATA_CYCLE = "SHSB-DATA-002"
    REQUIRED_INPUT_UNCONNECTED = "SHSB-DATA-003"
    NODE_UNREACHABLE = "SHSB-FLOW-006"
    PURE_NODE_UNUSED = "SHSB-DATA-004"
    LOWERING_UNSUPPORTED = "SHSB-LOWER-001"
    SYMBOL_UNRESOLVED = "SHSB-SYMBOL-001"
    SYMBOL_DUPLICATE = "SHSB-SYMBOL-002"
    IR_INVALID = "SHSB-IR-001"
    IR_VERSION_UNSUPPORTED = "SHSB-IR-002"


@dataclass(frozen=True, slots=True)
class Diagnostic:
    code: str
    severity: Severity
    message: str
    node_id: str | None = None
    pin_id: str | None = None
    edge_id: str | None = None
    remediation: str | None = None
    related_node_ids: tuple[str, ...] = ()

    def sort_key(self) -> tuple[str, str, str, str]:
        return (
            self.severity.value,
            self.code,
            self.node_id or "",
            self.message,
        )

    def to_dict(self) -> dict[str, object]:
        return {
            "code": self.code,
            "severity": self.severity.value,
            "message": self.message,
            "node_id": self.node_id,
            "pin_id": self.pin_id,
            "edge_id": self.edge_id,
            "remediation": self.remediation,
            "related_node_ids": list(self.related_node_ids),
        }

    @classmethod
    def from_dict(cls, payload: dict[str, object]) -> Diagnostic:
        if not isinstance(payload, dict):
            raise ValueError("Diagnostic must be an object")
        allowed = {
            "code",
            "severity",
            "message",
            "node_id",
            "pin_id",
            "edge_id",
            "remediation",
            "related_node_ids",
        }
        if set(payload) - allowed:
            raise ValueError(f"Unknown diagnostic fields: {sorted(set(payload) - allowed)}")
        try:
            return cls(
                code=str(payload["code"]),
                severity=Severity(str(payload["severity"])),
                message=str(payload["message"]),
                node_id=_optional_string(payload.get("node_id")),
                pin_id=_optional_string(payload.get("pin_id")),
                edge_id=_optional_string(payload.get("edge_id")),
                remediation=_optional_string(payload.get("remediation")),
                related_node_ids=tuple(str(x) for x in payload.get("related_node_ids", [])),
            )
        except (KeyError, TypeError, ValueError) as error:
            raise ValueError(f"Invalid diagnostic: {error}") from error


def _optional_string(value: object) -> str | None:
    if value is None:
        return None
    return str(value)
