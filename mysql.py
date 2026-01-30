from __future__ import annotations
import typing as t


class MySQL:
    class Parser:
        def _parse_type(self) -> t.Optional[object]:
            # MySQL BINARY keyword handling
            # if self._match(TokenType.BINARY, advance=False):
            #     data_type = self._parse_types(check_func=True, allow_identifiers=False)
            #     if isinstance(data_type, DataType):
            #         return Cast(this=self._parse_column(), to=data_type)
            
            # return super()._parse_type()
            pass
