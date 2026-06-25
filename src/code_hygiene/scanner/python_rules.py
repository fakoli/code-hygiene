"""Fast Python detectors implemented with the standard library only."""

from __future__ import annotations

import ast
import re
from typing import Iterable, Mapping

from code_hygiene.rules import RuleCard

from .types import Observation, make_observation

PRINT_PATTERN = re.compile(r"^\s*print\(")


def detect(source: str, *, file: str, cards_by_detector: Mapping[str, RuleCard]) -> list[Observation]:
    observations: list[Observation] = []
    observations.extend(_detect_debug_prints(source, file=file, cards_by_detector=cards_by_detector))

    ast_cards = {
        key: card
        for key, card in cards_by_detector.items()
        if key in {"python.ast.broad_except", "python.ast.mutable_default"}
    }
    if not ast_cards:
        return observations

    try:
        tree = ast.parse(source, filename=file)
    except SyntaxError:
        return observations

    lines = source.splitlines()
    broad_except_card = ast_cards.get("python.ast.broad_except")
    mutable_default_card = ast_cards.get("python.ast.mutable_default")

    for node in ast.walk(tree):
        if broad_except_card is not None and isinstance(node, ast.ExceptHandler) and _is_broad_handler(node):
            observations.append(_node_observation(broad_except_card, file=file, node=node, lines=lines))
        if mutable_default_card is not None and isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            observations.extend(_mutable_default_observations(mutable_default_card, file=file, node=node, lines=lines))

    return observations


def _detect_debug_prints(
    source: str,
    *,
    file: str,
    cards_by_detector: Mapping[str, RuleCard],
) -> list[Observation]:
    card = cards_by_detector.get("python.lexical.debug_print")
    if card is None:
        return []

    observations: list[Observation] = []
    for line_number, line in enumerate(source.splitlines(), start=1):
        if PRINT_PATTERN.search(line):
            observations.append(
                make_observation(
                    card,
                    file=file,
                    line=line_number,
                    col=line.index("print(") + 1,
                    span=line,
                )
            )
    return observations


def _is_broad_handler(node: ast.ExceptHandler) -> bool:
    if node.type is None:
        return True
    if isinstance(node.type, ast.Name):
        return node.type.id in {"Exception", "BaseException"}
    if isinstance(node.type, ast.Attribute):
        return node.type.attr in {"Exception", "BaseException"}
    if isinstance(node.type, ast.Tuple):
        return any(
            isinstance(item, ast.Name) and item.id in {"Exception", "BaseException"}
            for item in node.type.elts
        )
    return False


def _mutable_default_observations(
    card: RuleCard,
    *,
    file: str,
    node: ast.FunctionDef | ast.AsyncFunctionDef,
    lines: list[str],
) -> Iterable[Observation]:
    defaults = list(node.args.defaults)
    defaults.extend(default for default in node.args.kw_defaults if default is not None)
    for default in defaults:
        if isinstance(default, (ast.List, ast.Dict, ast.Set)):
            yield _node_observation(card, file=file, node=default, lines=lines)


def _node_observation(card: RuleCard, *, file: str, node: ast.AST, lines: list[str]) -> Observation:
    line = getattr(node, "lineno", 1)
    end_line = getattr(node, "end_lineno", line)
    col = getattr(node, "col_offset", 0) + 1
    span = "\n".join(lines[line - 1 : end_line]) if lines else None
    return make_observation(card, file=file, line=line, col=col, end_line=end_line, span=span)
