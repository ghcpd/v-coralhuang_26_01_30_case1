from __future__ import annotations
import typing as t
from parser import Parser


class MySQL:
    class Parser(Parser):
        def _parse_type(self, parse_interval: bool = True, fallback_to_identifier: bool = False) -> t.Optional[object]:
            # MySQL-specific overrides could go here (e.g., BINARY keyword handling)
            return super()._parse_type(parse_interval=parse_interval, fallback_to_identifier=fallback_to_identifier)

