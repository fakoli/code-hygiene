"""Language-neutral lexical detectors."""

from __future__ import annotations

import re
from typing import Mapping

from code_hygiene.rules import RuleCard

from .types import Observation, make_observation

TODO_PATTERN = re.compile(r"\b(?:TODO|FIXME|XXX|HACK)\b[:\s-]*(.*)", re.IGNORECASE)


def detect(source: str, *, file: str, cards_by_detector: Mapping[str, RuleCard]) -> list[Observation]:
    observations: list[Observation] = []
    todo_card = cards_by_detector.get("neutral.lexical.todo_comment")
    if todo_card is None:
        return observations

    for line_number, line in enumerate(source.splitlines(), start=1):
        match = TODO_PATTERN.search(line)
        if not match:
            continue
        observations.append(
            make_observation(
                todo_card,
                file=file,
                line=line_number,
                col=match.start() + 1,
                span=line,
            )
        )
    return observations
