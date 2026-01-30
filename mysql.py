from __future__ import annotations
import typing as t

from parser import Parser, TokenType, DataType


class MySQL:
    class Parser(Parser):
        """
        Example dialect-specific parser override. In real life this might handle
        MySQL-specific keywords like BINARY. The critical part for this bug is to
        preserve the signature of _parse_type and propagate the parse_interval flag
        so that STRUCT field names like 'interval' are not misparsed.
        """

        def _parse_type(
            self,
            parse_interval: bool = True,
            fallback_to_identifier: bool = False,
        ) -> t.Optional[object]:
            # Example (commented) MySQL BINARY keyword handling could go here.
            # if self._match(TokenType.BINARY, advance=False):
            #     data_type = self._parse_types(check_func=True, allow_identifiers=False)
            #     if isinstance(data_type, DataType):
            #         return Cast(this=self._parse_column(), to=data_type)

            # Delegate to base parser with the same flags to maintain behavior.
            return super()._parse_type(
                parse_interval=parse_interval,
                fallback_to_identifier=fallback_to_identifier,
            )
