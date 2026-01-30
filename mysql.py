from __future__ import annotations
import typing as t

from parser import Parser, TokenType, DataType


class MySQL:
    class Parser(Parser):
        def _parse_type(
            self,
            parse_interval: bool = True,
            fallback_to_identifier: bool = False,
        ) -> t.Optional[object]:
            # MySQL BINARY keyword handling
            if self._match_set({TokenType.BINARY}, advance=False):
                data_type = self._parse_types(check_func=True, allow_identifiers=False)
                if isinstance(data_type, DataType):
                    return data_type

            return super()._parse_type(
                parse_interval=parse_interval,
                fallback_to_identifier=fallback_to_identifier,
            )
