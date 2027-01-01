"""Shared code/graph document session with safe AST indexing and non-destructive sync."""

from __future__ import annotations

import ast
import copy
import hashlib
import os
import re
from pathlib import Path

from shsb.core.graph import (
    CommandStack,
    Graph,
    GraphStore,
    Node,
    Pin,
    PinDirection,
    pin_types_compatible,
)

START_MARKER = "# <shsb:generated-imports-and-calls>"
END_MARKER = "# </shsb:generated-imports-and-calls>"


def module_import_path(project_root: Path, source_path: Path) -> str:
    root = project_root.resolve()
    source = source_path.resolve()
    if not source.is_relative_to(root):
        raise ValueError("Referenced Python file must be inside the current project")
    relative = source.relative_to(root)
    parts = list(relative.with_suffix("").parts)
    if parts and parts[0] == "src":
        parts.pop(0)
    if parts and parts[-1] == "__init__":
        parts.pop()
    if not parts:
        raise ValueError("Cannot import a project root as a Python module")
    return ".".join(parts)


def graph_sidecar_path(project_root: Path, source_path: Path) -> Path:
    relative = source_path.resolve().relative_to(project_root.resolve())
    return project_root / ".shsb" / "graphs" / (relative.as_posix() + ".graph.json")


def _parameter_specs(function: ast.FunctionDef | ast.AsyncFunctionDef) -> list[dict[str, str]]:
    """Preserve Python's actual parameter calling conventions for graph pins."""
    args = function.args
    positional = [*args.posonlyargs, *args.args]
    defaults_by_name: dict[str, str] = {}
    if args.defaults:
        for arg, default in zip(positional[-len(args.defaults) :], args.defaults, strict=True):
            defaults_by_name[arg.arg] = ast.unparse(default)
    for arg, default in zip(args.kwonlyargs, args.kw_defaults, strict=True):
        if default is not None:
            defaults_by_name[arg.arg] = ast.unparse(default)
    specs: list[dict[str, str]] = []
    for arg in args.posonlyargs:
        spec = {"name": arg.arg, "kind": "positional_only"}
        if arg.annotation is not None:
            spec["annotation"] = ast.unparse(arg.annotation)
        if arg.arg in defaults_by_name:
            spec["default"] = defaults_by_name[arg.arg]
        specs.append(spec)
    for arg in args.args:
        spec = {"name": arg.arg, "kind": "positional_or_keyword"}
        if arg.annotation is not None:
            spec["annotation"] = ast.unparse(arg.annotation)
        if arg.arg in defaults_by_name:
            spec["default"] = defaults_by_name[arg.arg]
        specs.append(spec)
    if args.vararg:
        spec = {"name": args.vararg.arg, "kind": "var_positional"}
        if args.vararg.annotation is not None:
            spec["annotation"] = ast.unparse(args.vararg.annotation)
        specs.append(spec)
    for arg, default in zip(args.kwonlyargs, args.kw_defaults, strict=True):
        spec = {"name": arg.arg, "kind": "keyword_only"}
        if arg.annotation is not None:
            spec["annotation"] = ast.unparse(arg.annotation)
        if default is not None:
            spec["default"] = ast.unparse(default)
        specs.append(spec)
    if args.kwarg:
        spec = {"name": args.kwarg.arg, "kind": "var_keyword"}
        if args.kwarg.annotation is not None:
            spec["annotation"] = ast.unparse(args.kwarg.annotation)
        specs.append(spec)
    return specs


def _argument_details(
    function: ast.FunctionDef | ast.AsyncFunctionDef,
) -> tuple[list[str], dict[str, str], str]:
    args = function.args
    positional = [*args.posonlyargs, *args.args]
    defaults: dict[str, str] = {}
    if args.defaults:
        for arg, default in zip(positional[-len(args.defaults) :], args.defaults, strict=True):
            defaults[arg.arg] = ast.unparse(default)
    for arg, default in zip(args.kwonlyargs, args.kw_defaults, strict=True):
        if default is not None:
            defaults[arg.arg] = ast.unparse(default)
    names = [arg.arg for arg in positional] + [arg.arg for arg in args.kwonlyargs]
    if args.vararg:
        names.append("*" + args.vararg.arg)
    if args.kwarg:
        names.append("**" + args.kwarg.arg)
    parts = []
    for arg in args.posonlyargs:
        part = arg.arg
        if arg.annotation is not None:
            part += ": " + ast.unparse(arg.annotation)
        if arg.arg in defaults:
            part += "=" + defaults[arg.arg]
        parts.append(part)
    if args.posonlyargs:
        parts.append("/")
    for arg in args.args:
        part = arg.arg
        if arg.annotation is not None:
            part += ": " + ast.unparse(arg.annotation)
        if arg.arg in defaults:
            part += "=" + defaults[arg.arg]
        parts.append(part)
    if args.vararg:
        part = "*" + args.vararg.arg
        if args.vararg.annotation is not None:
            part += ": " + ast.unparse(args.vararg.annotation)
        parts.append(part)
    elif args.kwonlyargs:
        parts.append("*")
    for arg in args.kwonlyargs:
        part = arg.arg
        if arg.annotation is not None:
            part += ": " + ast.unparse(arg.annotation)
        if arg.arg in defaults:
            part += "=" + defaults[arg.arg]
        parts.append(part)
    if args.kwarg:
        part = "**" + args.kwarg.arg
        if args.kwarg.annotation is not None:
            part += ": " + ast.unparse(args.kwarg.annotation)
        parts.append(part)
    return names, defaults, ", ".join(parts)


class HybridDocumentSession:
    """A single file shared by code and graph views.

    Python source is authoritative. Graph layout and external function references
    are persisted in a sidecar and are never written into source unless explicitly
    requested by the user through apply_blueprint_to_source().
    """

    def __init__(self, project_root: Path, source_path: Path):
        self.project_root = project_root.resolve()
        self.source_path = source_path.resolve()
        if not self.source_path.is_relative_to(self.project_root):
            raise ValueError("Source file must be inside the opened project")
        self.sidecar_path = graph_sidecar_path(self.project_root, self.source_path)
        self.graph = GraphStore.load(self.sidecar_path) if self.sidecar_path.exists() else Graph()
        self.commands = CommandStack(self.graph)
        self.last_parse_error: str | None = None
        self.last_sync_warnings: list[str] = []
        self.refresh_from_source(self.source_path.read_text(encoding="utf-8"))

    @property
    def relative_path(self) -> str:
        return self.source_path.relative_to(self.project_root).as_posix()

    @staticmethod
    def _parameter_type(function, parameter_name):
        for arg in (*function.args.posonlyargs, *function.args.args, *function.args.kwonlyargs):
            if arg.arg == parameter_name and arg.annotation is not None:
                return ast.unparse(arg.annotation)
        return "any"

    def save_graph(self) -> None:
        GraphStore.save(self.graph, self.sidecar_path)

    def refresh_from_source(self, source: str) -> bool:
        try:
            tree = ast.parse(source, filename=str(self.source_path))
        except SyntaxError as error:
            self.last_parse_error = f"Syntax error on line {error.lineno}: {error.msg}"
            return False

        # Work with detached objects so parsing/reconciliation cannot partially
        # mutate the last valid graph when a source refresh fails.
        previous_nodes = copy.deepcopy(self.graph.nodes)
        current_nodes = copy.deepcopy(previous_nodes)
        existing = {
            node.metadata.get("symbol_key"): node
            for node in current_nodes.values()
            if node.metadata.get("kind") in {"module", "function_definition"}
            and node.metadata.get("symbol_key")
        }
        retained_nodes = [
            node
            for node in current_nodes.values()
            if node.metadata.get("kind") not in {"module", "function_definition"}
        ]
        warnings: list[str] = []
        for reference in retained_nodes:
            reference_kind = reference.metadata.get("kind")
            if reference_kind == "file_reference":
                relative_path = reference.metadata.get("source_path")
                if isinstance(relative_path, str):
                    try:
                        reference.metadata["import_path"] = module_import_path(
                            self.project_root, self.project_root / relative_path
                        )
                    except ValueError as error:
                        warnings.append(f"File reference {reference.name!r} is invalid: {error}")
            elif reference_kind == "function_reference":
                relative_path = reference.metadata.get("source_path")
                symbol = reference.metadata.get("symbol")
                if not isinstance(relative_path, str) or not isinstance(symbol, str):
                    warnings.append(
                        f"Function reference {reference.name!r} has incomplete identity"
                    )
                    continue
                target_path = (self.project_root / relative_path).resolve()
                try:
                    target_tree = ast.parse(
                        target_path.read_text(encoding="utf-8"), filename=str(target_path)
                    )
                except (OSError, UnicodeError, SyntaxError) as error:
                    warnings.append(f"Could not refresh {symbol}: {error}")
                    continue
                definition = next(
                    (
                        item
                        for item in target_tree.body
                        if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef))
                        and item.name == symbol
                    ),
                    None,
                )
                if definition is None:
                    warnings.append(f"Referenced function {symbol!r} no longer exists")
                    continue
                names, defaults, signature = _argument_details(definition)
                specs = _parameter_specs(definition)
                reference.inputs = [
                    Pin("exec_in", "Exec In", PinDirection.INPUT, "exec"),
                    *[
                        Pin(
                            "arg_" + str(index),
                            spec["name"],
                            PinDirection.INPUT,
                            spec.get("annotation", "any"),
                        )
                        for index, spec in enumerate(specs)
                    ],
                ]
                return_type = (
                    ast.unparse(definition.returns) if definition.returns is not None else "any"
                )
                reference.outputs = [
                    Pin("exec_out", "Exec Out", PinDirection.OUTPUT, "exec"),
                    Pin("return", "Return", PinDirection.OUTPUT, return_type),
                ]
                reference.metadata.update(
                    {
                        "import_path": module_import_path(self.project_root, target_path),
                        "parameters": names,
                        "parameter_specs": specs,
                        "defaults": defaults,
                        "signature": symbol + "(" + signature + ")",
                        "is_async": isinstance(definition, ast.AsyncFunctionDef),
                        "return_type": return_type,
                        "source_hash": hashlib.sha256(target_path.read_bytes()).hexdigest(),
                    }
                )
        nodes: dict[str, Node] = {}
        module_key = "module:" + self.relative_path
        module_node = existing.get(module_key)
        if module_node is None:
            module_node = Node.create(self.source_path.name, 50, 50, "module")
        module_node.name = self.source_path.name
        if not any(pin.id == "exec_in" for pin in module_node.inputs):
            module_node.inputs.insert(0, Pin("exec_in", "Exec In", PinDirection.INPUT, "exec"))
        if not any(pin.id == "exec_out" for pin in module_node.outputs):
            module_node.outputs.insert(0, Pin("exec_out", "Exec Out", PinDirection.OUTPUT, "exec"))
        module_node.metadata.update(
            {
                "kind": "module",
                "symbol_key": module_key,
                "source_path": self.relative_path,
                "import_path": module_import_path(self.project_root, self.source_path),
            }
        )
        nodes[module_node.id] = module_node

        for item in tree.body:
            if not isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            key = "function:" + item.name
            node = existing.get(key)
            if node is None:
                node = Node.create(item.name, 300, 100 + len(nodes) * 145, "function")
            parameter_names, defaults, signature = _argument_details(item)
            parameter_specs = _parameter_specs(item)
            previous_graph_name = node.name
            original_symbol = node.metadata.get("original_symbol", item.name)
            node.name = (
                previous_graph_name
                if original_symbol == item.name and previous_graph_name != item.name
                else item.name
            )
            node.inputs = [
                Pin("exec_in", "Exec In", PinDirection.INPUT, "exec"),
                *[
                    Pin(
                        "arg_" + str(index),
                        spec["name"],
                        PinDirection.INPUT,
                        spec.get("annotation", "any"),
                    )
                    for index, spec in enumerate(parameter_specs)
                ],
            ]
            return_type = ast.unparse(item.returns) if item.returns is not None else "any"
            node.outputs = [
                Pin("exec_out", "Exec Out", PinDirection.OUTPUT, "exec"),
                Pin("return", "Return", PinDirection.OUTPUT, return_type),
            ]
            node.metadata.update(
                {
                    "kind": "function_definition",
                    "node_type": "function_definition",
                    "symbol_key": key,
                    "source_path": self.relative_path,
                    "symbol": item.name,
                    "original_symbol": node.metadata.get("original_symbol", item.name),
                    "lineno": item.lineno,
                    "signature": item.name + "(" + signature + ")",
                    "parameters": parameter_names,
                    "parameter_specs": parameter_specs,
                    "defaults": defaults,
                    "is_async": isinstance(item, ast.AsyncFunctionDef),
                    "return_type": return_type,
                    "source_hash": hashlib.sha256(source.encode("utf-8")).hexdigest(),
                }
            )
            nodes[node.id] = node

        for node in retained_nodes:
            nodes[node.id] = node

        connections = {}
        for edge_id, edge in self.graph.connections.items():
            source_node = nodes.get(edge.source_node_id)
            target_node = nodes.get(edge.target_node_id)
            if source_node is None or target_node is None:
                warnings.append(f"Removed connection {edge_id[:8]}: endpoint node no longer exists")
                continue
            try:
                source_pin = source_node.pin(edge.source_pin_id)
                target_pin = target_node.pin(edge.target_pin_id)
                previous_source_pin = previous_nodes[edge.source_node_id].pin(edge.source_pin_id)
                previous_target_pin = previous_nodes[edge.target_node_id].pin(edge.target_pin_id)
            except (KeyError, ValueError):
                warnings.append(f"Removed connection {edge_id[:8]}: endpoint pin no longer exists")
                continue
            if (
                source_pin.name != previous_source_pin.name
                or target_pin.name != previous_target_pin.name
            ):
                warnings.append(
                    f"Removed connection {edge_id[:8]}: connected parameter identity changed"
                )
                continue
            if (
                source_pin.direction is not PinDirection.OUTPUT
                or target_pin.direction is not PinDirection.INPUT
            ):
                warnings.append(f"Removed connection {edge_id[:8]}: pin directions changed")
                continue
            if not pin_types_compatible(source_pin.data_type, target_pin.data_type):
                warnings.append(f"Removed connection {edge_id[:8]}: pin types are incompatible")
                continue
            connections[edge_id] = copy.deepcopy(edge)

        groups = {}
        for node in nodes.values():
            node.group_id = None
        for group_id, original_group in self.graph.groups.items():
            group = copy.deepcopy(original_group)
            members = [node_id for node_id in group.node_ids if node_id in nodes]
            if len(members) >= 2:
                group.node_ids = members
                groups[group_id] = group
                for node_id in members:
                    nodes[node_id].group_id = group_id
        self.graph.nodes = nodes
        self.graph.connections = connections
        self.graph.groups = groups
        self.last_parse_error = None
        self.last_sync_warnings = warnings
        self.commands.clear()
        return True

    def add_file_reference(self, target_path: Path, x: float, y: float) -> Node:
        target = target_path.resolve()
        if not target.is_file():
            raise ValueError(f"Referenced project file does not exist: {target}")
        if not target.is_relative_to(self.project_root):
            raise ValueError("Referenced file must be inside the current project")
        import_path = (
            module_import_path(self.project_root, target) if target.suffix == ".py" else None
        )
        node_type = "module" if target.suffix == ".py" else "asset"
        node = Node.create(target.name, x, y, node_type)
        node.inputs.insert(0, Pin("exec_in", "Exec In", PinDirection.INPUT, "exec"))
        node.outputs.insert(0, Pin("exec_out", "Exec Out", PinDirection.OUTPUT, "exec"))
        node.metadata = {
            "kind": "file_reference",
            "node_type": node_type,
            "source_path": target.relative_to(self.project_root).as_posix(),
            "import_path": import_path,
            "symbol_key": "file-ref:" + target.relative_to(self.project_root).as_posix(),
        }
        self.commands.execute(lambda graph: graph.add_node(node))
        return node

    def add_function_reference(self, target_path: Path, symbol: str, x: float, y: float) -> Node:
        target = target_path.resolve()
        if not target.is_relative_to(self.project_root) or target.suffix != ".py":
            raise ValueError("Function references must target a Python file inside this project")
        source = target.read_text(encoding="utf-8")
        tree = ast.parse(source, filename=str(target))
        definition = next(
            (
                item
                for item in tree.body
                if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)) and item.name == symbol
            ),
            None,
        )
        if definition is None:
            raise ValueError(f"Top-level function {symbol!r} was not found in {target.name}")
        names, defaults, signature = _argument_details(definition)
        parameter_specs = _parameter_specs(definition)
        module = module_import_path(self.project_root, target)
        node = Node.create(symbol, x, y, "callable")
        node.inputs = [
            Pin("exec_in", "Exec In", PinDirection.INPUT, "exec"),
            *[
                Pin(
                    "arg_" + str(index),
                    spec["name"],
                    PinDirection.INPUT,
                    spec.get("annotation", "any"),
                )
                for index, spec in enumerate(parameter_specs)
            ],
        ]
        return_type = ast.unparse(definition.returns) if definition.returns is not None else "any"
        node.outputs = [
            Pin("exec_out", "Exec Out", PinDirection.OUTPUT, "exec"),
            Pin("return", "Return", PinDirection.OUTPUT, return_type),
        ]
        node.metadata = {
            "kind": "function_reference",
            "node_type": "callable",
            "source_path": target.relative_to(self.project_root).as_posix(),
            "import_path": module,
            "symbol": symbol,
            "signature": symbol + "(" + signature + ")",
            "parameters": names,
            "parameter_specs": parameter_specs,
            "defaults": defaults,
            "is_async": isinstance(definition, ast.AsyncFunctionDef),
            "return_type": return_type,
            "symbol_key": "function-ref:" + module + ":" + symbol,
        }
        self.commands.execute(lambda graph: graph.add_node(node))
        return node

    def apply_blueprint_to_source(self, source: str) -> str:
        """Apply safe definition renames and a managed import/call block.

        Text outside the uniquely delimited managed block and AST definition-name
        tokens is preserved byte-for-byte. The caller decides when to save the file.
        """
        try:
            tree = ast.parse(source, filename=str(self.source_path))
        except SyntaxError as error:
            raise ValueError(
                f"Cannot apply Blueprint while source has syntax errors: {error}"
            ) from error

        lines = source.splitlines(keepends=True)
        rename_map = {
            node.metadata.get("original_symbol"): node.name
            for node in self.graph.nodes.values()
            if node.metadata.get("kind") == "function_definition"
            and node.metadata.get("original_symbol")
            and node.metadata.get("original_symbol") != node.name
        }
        definitions = [
            item for item in tree.body if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef))
        ]
        for original, renamed in rename_map.items():
            definition = next((item for item in definitions if item.name == original), None)
            if definition is None:
                continue
            index = definition.lineno - 1
            prefix = "async def" if isinstance(definition, ast.AsyncFunctionDef) else "def"
            pattern = r"^(\s*" + prefix + r"\s+)" + re.escape(original) + r"(?=\s*\()"
            lines[index], count = re.subn(
                pattern, lambda match: match.group(1) + renamed, lines[index], count=1
            )
            if not count:
                raise ValueError(
                    f"Could not safely locate definition name {original!r} on line {index + 1}"
                )

        imports: set[str] = set()
        calls: list[str] = []
        for node in self.graph.nodes.values():
            kind = node.metadata.get("kind")
            if kind not in {"file_reference", "function_reference"}:
                continue
            relative_source = node.metadata.get("source_path")
            if not isinstance(relative_source, str) or not relative_source:
                raise ValueError(f"Reference node {node.name!r} has no source file identity")
            target_path = (self.project_root / relative_source).resolve()
            module = module_import_path(self.project_root, target_path)
            if not target_path.is_file():
                raise ValueError(f"Referenced project file no longer exists: {relative_source}")
            if kind == "file_reference":
                alias = "__shsb_" + node.id[:8]
                if target_path.suffix == ".py":
                    imports.add(f"import {module} as {alias}")
                else:
                    imports.add("from pathlib import Path")
                    relative_to_source = os.path.relpath(
                        target_path, self.source_path.parent
                    ).replace("\\", "/")
                    calls.append(
                        alias
                        + " = (Path(__file__).resolve().parent / "
                        + repr(relative_to_source)
                        + ").resolve()"
                    )
                continue

            symbol = node.metadata.get("symbol")
            if not isinstance(symbol, str) or not symbol.isidentifier():
                raise ValueError(f"Function reference {node.name!r} has an invalid symbol name")
            try:
                target_tree = ast.parse(
                    target_path.read_text(encoding="utf-8"), filename=str(target_path)
                )
            except (OSError, UnicodeError, SyntaxError) as error:
                raise ValueError(
                    f"Cannot resolve function reference {module}.{symbol}: {error}"
                ) from error
            definition = next(
                (
                    item
                    for item in target_tree.body
                    if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef))
                    and item.name == symbol
                ),
                None,
            )
            if definition is None:
                raise ValueError(f"Referenced function {module}.{symbol} no longer exists")
            current_specs = _parameter_specs(definition)
            stored_specs = node.metadata.get("parameter_specs", [])
            if "parameter_specs" in node.metadata and stored_specs != current_specs:
                raise ValueError(
                    f"The signature of {module}.{symbol} changed since this Blueprint was refreshed. "
                    "Save or re-parse the source document before applying the Blueprint."
                )
            if isinstance(definition, ast.AsyncFunctionDef):
                raise ValueError(
                    f"{module}.{symbol} is async; automatic async call scaffolding is not supported yet"
                )

            alias = "__shsb_" + node.id[:8]
            imports.add(f"from {module} import {symbol} as {alias}")
            specs = node.metadata.get("parameter_specs")
            if not isinstance(specs, list):
                defaults = node.metadata.get("defaults", {})
                specs = [
                    {
                        "name": parameter,
                        "kind": "positional_or_keyword",
                        **({"default": defaults[parameter]} if parameter in defaults else {}),
                    }
                    for parameter in node.metadata.get("parameters", [])
                ]
            connected = {
                edge.target_pin_id: edge.source_node_id
                for edge in self.graph.connections.values()
                if edge.target_node_id == node.id
            }
            missing: list[str] = []

            def input_expression(index: int, parameter_name: str) -> str | None:
                source_id = connected.get("arg_" + str(index))
                if source_id is None:
                    return None
                source_node = self.graph.nodes.get(source_id)
                expression = source_node.metadata.get("expression") if source_node else None
                if not isinstance(expression, str) or not expression.strip():
                    missing.append(parameter_name)
                    return None
                try:
                    ast.parse(expression, mode="eval")
                except SyntaxError:
                    missing.append(parameter_name)
                    return None
                return expression.strip()

            positional_specs = [
                (index, spec)
                for index, spec in enumerate(specs)
                if spec.get("kind") == "positional_only"
            ]
            positional_values: list[str | None] = []
            last_required_position = -1
            for index, spec in positional_specs:
                name = spec["name"]
                expression = input_expression(index, name)
                default = spec.get("default")
                if expression is not None:
                    positional_values.append(expression)
                    last_required_position = len(positional_values) - 1
                elif default is not None:
                    positional_values.append(default)
                else:
                    positional_values.append("None")
                    missing.append(name)
                    last_required_position = len(positional_values) - 1
            positional_args = positional_values[: last_required_position + 1]
            unpacked_positional: list[str] = []
            keyword_args: list[str] = []
            unpacked_keywords: list[str] = []

            for index, spec in enumerate(specs):
                name = spec.get("name", "")
                parameter_kind = spec.get("kind")
                if parameter_kind == "positional_only":
                    continue
                expression = input_expression(index, name)
                if parameter_kind in {"positional_or_keyword", "keyword_only"}:
                    if expression is not None:
                        keyword_args.append(name + "=" + expression)
                    elif spec.get("default") is None:
                        keyword_args.append(name + "=None")
                        missing.append(name)
                elif parameter_kind == "var_positional" and expression is not None:
                    unpacked_positional.append("*" + expression)
                elif parameter_kind == "var_keyword" and expression is not None:
                    unpacked_keywords.append("**" + expression)

            call_args = positional_args + unpacked_positional + keyword_args + unpacked_keywords
            calls.append(
                "# TODO: supply " + ", ".join(dict.fromkeys(missing)) + " for " + symbol
                if missing
                else "# Call " + symbol
            )
            calls.append("result_" + node.id[:8] + " = " + alias + "(" + ", ".join(call_args) + ")")

        block_lines = [START_MARKER]
        block_lines.extend(sorted(imports))
        if imports and calls:
            block_lines.append("")
        block_lines.extend(calls)
        block_lines.append(END_MARKER)
        newline = "\r\n" if "\r\n" in source else "\n"
        block = newline.join(block_lines)
        updated = "".join(lines)
        marker_pattern = re.compile(
            re.escape(START_MARKER) + r".*?" + re.escape(END_MARKER), re.DOTALL
        )
        matches = list(marker_pattern.finditer(updated))
        if len(matches) > 1:
            raise ValueError("Multiple SH-SB generated blocks found; refusing a destructive update")
        if matches:
            result = updated[: matches[0].start()] + block + updated[matches[0].end() :]
        else:
            if not updated:
                result = block + newline
            else:
                separator = newline if updated.endswith(("\n", "\r")) else newline * 2
                result = updated + separator + block + newline
        try:
            ast.parse(result, filename=str(self.source_path))
        except SyntaxError as error:
            raise ValueError(f"Generated Blueprint code is not valid Python: {error}") from error
        return result
