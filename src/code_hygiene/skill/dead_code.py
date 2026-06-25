"""Scoped dead-code analysis and conservative removal."""

from __future__ import annotations

import ast
from dataclasses import dataclass


@dataclass(frozen=True)
class DeadSymbol:
    name: str
    line: int
    end_line: int
    kind: str


class _UsageVisitor(ast.NodeVisitor):
    def __init__(self) -> None:
        self.defined: dict[str, ast.AST] = {}
        self.used: set[str] = set()

    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
        self.defined.setdefault(node.name, node)
        for default in node.args.defaults:
            self.visit(default)
        for decorator in node.decorator_list:
            self.visit(decorator)
        for stmt in node.body:
            self.visit(stmt)

    def visit_ClassDef(self, node: ast.ClassDef) -> None:
        self.defined.setdefault(node.name, node)
        for base in node.bases:
            self.visit(base)
        for stmt in node.body:
            self.visit(stmt)

    def visit_Name(self, node: ast.Name) -> None:
        if isinstance(node.ctx, ast.Load):
            self.used.add(node.id)

    def visit_Assign(self, node: ast.Assign) -> None:
        for target in node.targets:
            if isinstance(target, ast.Name) and target.id == "__all__":
                self.used.update(_string_values(node.value))
        self.generic_visit(node)


def find_removable_private_defs(source: str) -> list[DeadSymbol]:
    """Return unused private top-level defs only; public APIs are preserved."""

    tree = ast.parse(source)
    visitor = _UsageVisitor()
    visitor.visit(tree)
    removable: list[DeadSymbol] = []
    for name, node in visitor.defined.items():
        if not name.startswith("_") or name.startswith("__"):
            continue
        if name in visitor.used:
            continue
        end_line = getattr(node, "end_lineno", getattr(node, "lineno", 1))
        removable.append(DeadSymbol(name, getattr(node, "lineno", 1), end_line, type(node).__name__))
    return removable


def remove_dead_private_defs(source: str) -> str:
    symbols = find_removable_private_defs(source)
    if not symbols:
        return source
    remove_lines: set[int] = set()
    for symbol in symbols:
        remove_lines.update(range(symbol.line, symbol.end_line + 1))
    lines = source.splitlines()
    kept = [line for index, line in enumerate(lines, start=1) if index not in remove_lines]
    return "\n".join(kept).rstrip() + ("\n" if source.endswith("\n") else "")


def _string_values(node: ast.AST) -> set[str]:
    if isinstance(node, (ast.List, ast.Tuple, ast.Set)):
        return {item.value for item in node.elts if isinstance(item, ast.Constant) and isinstance(item.value, str)}
    return set()
