"""Shared code/graph document session with safe AST indexing and non-destructive sync."""

from __future__ import annotations

import ast
import hashlib
import re
from pathlib import Path

from shsb.core.graph import CommandStack, Graph, GraphStore, Node, Pin, PinDirection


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
    for arg in positional:
        piece = arg.arg
        if arg.annotation is not None:
            piece += ": " + ast.unparse(arg.annotation)
        if arg.arg in defaults:
            piece += "=" + defaults[arg.arg]
        parts.append(piece)
    if args.vararg:
        parts.append("*" + args.vararg.arg)
    for arg in args.kwonlyargs:
        piece = arg.arg
        if arg.annotation is not None:
            piece += ": " + ast.unparse(arg.annotation)
        if arg.arg in defaults:
            piece += "=" + defaults[arg.arg]
        parts.append(piece)
    if args.kwarg:
        parts.append("**" + args.kwarg.arg)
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

        existing = {
            node.metadata.get("symbol_key"): node
            for node in self.graph.nodes.values()
            if node.metadata.get("symbol_key")
        }
        retained_references = [
            node
            for node in self.graph.nodes.values()
            if node.metadata.get("kind") in {"function_reference", "file_reference"}
        ]
        nodes: dict[str, Node] = {}
        module_key = "module:" + self.relative_path
        module_node = existing.get(module_key)
        if module_node is None:
            module_node = Node.create(self.source_path.name, 50, 50, "module")
        module_node.name = self.source_path.name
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
            previous_graph_name = node.name
            original_symbol = node.metadata.get("original_symbol", item.name)
            node.name = (
                previous_graph_name
                if original_symbol == item.name and previous_graph_name != item.name
                else item.name
            )
            node.inputs = [
                Pin("arg_" + str(index), name, PinDirection.INPUT, self._parameter_type(item, name))
                for index, name in enumerate(parameter_names)
            ]
            node.outputs = [Pin("return", "Return", PinDirection.OUTPUT, "any")]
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
                    "defaults": defaults,
                    "is_async": isinstance(item, ast.AsyncFunctionDef),
                    "source_hash": hashlib.sha256(source.encode("utf-8")).hexdigest(),
                }
            )
            nodes[node.id] = node

        for node in retained_references:
            nodes[node.id] = node
        valid_ids = set(nodes)
        connections = {
            key: edge
            for key, edge in self.graph.connections.items()
            if edge.source_node_id in valid_ids and edge.target_node_id in valid_ids
        }
        groups = {}
        for node in nodes.values():
            node.group_id = None
        for group_id, group in self.graph.groups.items():
            members = [node_id for node_id in group.node_ids if node_id in valid_ids]
            if len(members) >= 2:
                group.node_ids = members
                groups[group_id] = group
                for node_id in members:
                    nodes[node_id].group_id = group_id
        self.graph.nodes = nodes
        self.graph.connections = connections
        self.graph.groups = groups
        self.last_parse_error = None
        self.commands.clear()
        return True

    def add_file_reference(self, target_path: Path, x: float, y: float) -> Node:
        target = target_path.resolve()
        import_path = module_import_path(self.project_root, target)
        node = Node.create(target.name, x, y, "module")
        node.metadata = {
            "kind": "file_reference",
            "node_type": "module",
            "source_path": target.relative_to(self.project_root).as_posix(),
            "import_path": import_path,
            "symbol_key": "file-ref:" + import_path,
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
        module = module_import_path(self.project_root, target)
        node = Node.create(symbol, x, y, "callable")
        node.inputs = [
            Pin(
                "arg_" + str(index),
                name,
                PinDirection.INPUT,
                self._parameter_type(definition, name),
            )
            for index, name in enumerate(names)
        ]
        node.outputs = [Pin("return", "Return", PinDirection.OUTPUT, "any")]
        node.metadata = {
            "kind": "function_reference",
            "node_type": "callable",
            "source_path": target.relative_to(self.project_root).as_posix(),
            "import_path": module,
            "symbol": symbol,
            "signature": symbol + "(" + signature + ")",
            "parameters": names,
            "defaults": defaults,
            "is_async": isinstance(definition, ast.AsyncFunctionDef),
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

        lines = source.splitlines()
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

        imports: dict[str, str] = {}
        calls: list[str] = []
        for node in self.graph.nodes.values():
            if node.metadata.get("kind") == "file_reference":
                module = node.metadata["import_path"]
                alias = "__shsb_" + node.id[:8]
                imports[f"import {module} as {alias}"] = alias
                continue
            if node.metadata.get("kind") != "function_reference":
                continue
            module = node.metadata["import_path"]
            symbol = node.metadata["symbol"]
            alias = "__shsb_" + node.id[:8]
            imports[f"from {module} import {symbol} as {alias}"] = alias
            parameters = node.metadata.get("parameters", [])
            defaults = node.metadata.get("defaults", {})
            connected = {
                edge.target_pin_id: edge.source_node_id
                for edge in self.graph.connections.values()
                if edge.target_node_id == node.id
            }
            arguments = []
            missing = []
            for index, parameter in enumerate(parameters):
                if parameter.startswith("*"):
                    continue
                pin_id = "arg_" + str(index)
                source_id = connected.get(pin_id)
                if source_id:
                    source_node = self.graph.nodes[source_id]
                    expression = source_node.metadata.get("expression")
                    if not expression:
                        expression = "None"
                        missing.append(parameter)
                    else:
                        try:
                            ast.parse(expression, mode="eval")
                        except SyntaxError:
                            expression = "None"
                            missing.append(parameter)
                    arguments.append(parameter + "=" + expression)
                elif parameter in defaults:
                    arguments.append(parameter + "=" + defaults[parameter])
                else:
                    arguments.append(parameter + "=None")
                    missing.append(parameter)
            call = alias + "(" + ", ".join(arguments) + ")"
            calls.append(
                "# TODO: supply " + ", ".join(missing) + " for " + symbol
                if missing
                else "# Call " + symbol
            )
            calls.append("result_" + node.id[:8] + " = " + call)

        block_lines = [START_MARKER]
        block_lines.extend(sorted(imports))
        if imports and calls:
            block_lines.append("")
        block_lines.extend(calls)
        block_lines.append(END_MARKER)
        block = "\n".join(block_lines)
        updated = "\n".join(lines)
        marker_pattern = re.compile(
            re.escape(START_MARKER) + r".*?" + re.escape(END_MARKER), re.DOTALL
        )
        matches = list(marker_pattern.finditer(updated))
        if len(matches) > 1:
            raise ValueError("Multiple SH-SB generated blocks found; refusing a destructive update")
        if matches:
            result = updated[: matches[0].start()] + block + updated[matches[0].end() :]
        else:
            result = updated.rstrip() + "\n\n" + block + "\n"
        if source.endswith(("\n", "\r")) and not result.endswith("\n"):
            result += "\n"
        return result
