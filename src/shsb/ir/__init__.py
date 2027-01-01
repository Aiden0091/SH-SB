"""Versioned intermediate representation for SH-SB."""

from shsb.ir.diagnostics import Diagnostic, DiagnosticCode, Severity
from shsb.ir.model import (
    IR_VERSION,
    IRBlock,
    IRFunction,
    IRLiteral,
    IRModule,
    IRParameter,
    IRPrint,
    IRSymbol,
    SourceOrigin,
)
from shsb.ir.serializer import IRSerializationError, IRSerializer
from shsb.ir.types import TypeDescriptor, TypeKind
from shsb.ir.validator import IRValidator

__all__ = [
    "Diagnostic",
    "DiagnosticCode",
    "IRBlock",
    "IRFunction",
    "IRLiteral",
    "IRModule",
    "IRParameter",
    "IRPrint",
    "IRSerializationError",
    "IRSerializer",
    "IRSymbol",
    "IRValidator",
    "IR_VERSION",
    "Severity",
    "SourceOrigin",
    "TypeDescriptor",
    "TypeKind",
]
