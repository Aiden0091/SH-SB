"""Serializable type metadata for Python-dynamic graph values."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
from typing import Any


class TypeKind(StrEnum):
    ANY = "any"
    NONE = "none"
    ATOM = "atom"
    GENERIC = "generic"
    UNION = "union"
    CALLABLE = "callable"
    SYMBOL = "symbol"
    OPAQUE = "opaque"


@dataclass(frozen=True, slots=True)
class TypeDescriptor:
    """A non-executable description of a Python value/type.

    Descriptors are metadata. They never constrain data-pin connections and
    deserializing one never imports or evaluates the referenced Python type.
    """

    kind: TypeKind
    name: str | None = None
    arguments: tuple[TypeDescriptor, ...] = ()
    return_type: TypeDescriptor | None = None

    def __post_init__(self) -> None:
        if self.kind in {TypeKind.ATOM, TypeKind.GENERIC, TypeKind.SYMBOL, TypeKind.OPAQUE}:
            if not self.name or not self.name.strip():
                raise ValueError(f"{self.kind.value} type requires a non-empty name")
        elif self.name is not None:
            raise ValueError(f"{self.kind.value} type cannot have a name")

        if self.kind is TypeKind.UNION and len(self.arguments) < 2:
            raise ValueError("Union type requires at least two members")
        if self.kind is TypeKind.GENERIC and not self.arguments:
            raise ValueError("Generic type requires at least one type argument")
        if self.kind is not TypeKind.UNION and self.kind is not TypeKind.GENERIC:
            if self.kind is not TypeKind.CALLABLE and self.arguments:
                raise ValueError(f"{self.kind.value} type cannot have arguments")
        if self.kind is TypeKind.CALLABLE and self.return_type is None:
            raise ValueError("Callable type requires a return type")
        if self.kind is not TypeKind.CALLABLE and self.return_type is not None:
            raise ValueError(f"{self.kind.value} type cannot have a return type")

    @classmethod
    def any(cls) -> TypeDescriptor:
        return cls(TypeKind.ANY)

    @classmethod
    def none(cls) -> TypeDescriptor:
        return cls(TypeKind.NONE)

    @classmethod
    def atom(cls, name: str) -> TypeDescriptor:
        return cls(TypeKind.ATOM, name=name)

    @classmethod
    def generic(cls, name: str, *arguments: TypeDescriptor) -> TypeDescriptor:
        return cls(TypeKind.GENERIC, name=name, arguments=tuple(arguments))

    @classmethod
    def union(cls, *members: TypeDescriptor) -> TypeDescriptor:
        flattened: list[TypeDescriptor] = []
        for member in members:
            candidates = member.arguments if member.kind is TypeKind.UNION else (member,)
            for candidate in candidates:
                if candidate not in flattened:
                    flattened.append(candidate)
        if len(flattened) == 1:
            return flattened[0]
        return cls(TypeKind.UNION, arguments=tuple(flattened))

    @classmethod
    def callable(
        cls,
        *parameters: TypeDescriptor,
        return_type: TypeDescriptor,
    ) -> TypeDescriptor:
        return cls(TypeKind.CALLABLE, arguments=tuple(parameters), return_type=return_type)

    @classmethod
    def symbol(cls, qualified_name: str) -> TypeDescriptor:
        return cls(TypeKind.SYMBOL, name=qualified_name)

    @classmethod
    def opaque(cls, type_id: str) -> TypeDescriptor:
        return cls(TypeKind.OPAQUE, name=type_id)

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> TypeDescriptor:
        if not isinstance(payload, dict):
            raise ValueError("Type descriptor must be an object")
        allowed = {"kind", "name", "arguments", "return_type"}
        unknown = set(payload) - allowed
        if unknown:
            raise ValueError(f"Unknown type descriptor fields: {sorted(unknown)}")
        try:
            kind = TypeKind(payload["kind"])
            arguments = tuple(cls.from_dict(item) for item in payload.get("arguments", []))
            return_type_payload = payload.get("return_type")
            return cls(
                kind=kind,
                name=payload.get("name"),
                arguments=arguments,
                return_type=(
                    cls.from_dict(return_type_payload) if return_type_payload is not None else None
                ),
            )
        except (KeyError, TypeError, ValueError) as error:
            raise ValueError(f"Invalid type descriptor: {error}") from error

    def to_dict(self) -> dict[str, Any]:
        result: dict[str, Any] = {"kind": self.kind.value}
        if self.name is not None:
            result["name"] = self.name
        if self.arguments:
            result["arguments"] = [item.to_dict() for item in self.arguments]
        if self.return_type is not None:
            result["return_type"] = self.return_type.to_dict()
        return result

    def display_name(self) -> str:
        if self.kind is TypeKind.ANY:
            return "Any"
        if self.kind is TypeKind.NONE:
            return "None"
        if self.kind is TypeKind.UNION:
            return " | ".join(item.display_name() for item in self.arguments)
        if self.kind is TypeKind.CALLABLE:
            params = ", ".join(item.display_name() for item in self.arguments)
            return f"Callable[[{params}], {self.return_type.display_name()}]"
        if self.kind is TypeKind.GENERIC:
            args = ", ".join(item.display_name() for item in self.arguments)
            return f"{self.name}[{args}]"
        return self.name or "Any"

    def to_graph_annotation(self) -> str:
        """Return a display/storage annotation string, not executable Python."""
        if self.kind is TypeKind.ANY:
            return "any"
        if self.kind is TypeKind.NONE:
            return "None"
        if self.kind is TypeKind.UNION:
            return " | ".join(item.to_graph_annotation() for item in self.arguments)
        if self.kind is TypeKind.GENERIC:
            return f"{self.name}[{', '.join(x.to_graph_annotation() for x in self.arguments)}]"
        if self.kind is TypeKind.CALLABLE:
            return "callable"
        return self.name or "any"


ANY = TypeDescriptor.any()
NONE = TypeDescriptor.none()
BOOL = TypeDescriptor.atom("bool")
INT = TypeDescriptor.atom("int")
FLOAT = TypeDescriptor.atom("float")
STR = TypeDescriptor.atom("str")
BYTES = TypeDescriptor.atom("bytes")
PATH = TypeDescriptor.atom("Path")
