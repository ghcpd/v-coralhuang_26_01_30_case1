from __future__ import annotations
import typing as t

from parser import Parser, TokenType, DataType, Expression


class Cast(Expression):
    def __init__(self, this: Expression, to: DataType):
        self.this = this
        self.to = to

    def _repr_fields(self) -> dict:
        return {"this": self.this, "to": self.to}


class MySQL:
    class Parser(Parser):
        """
        Example MySQL dialect parser overriding _parse_type while preserving
        flags like parse_interval/fallback_to_identifier.
        """

        def _parse_type(
            self,
            parse_interval: bool = True,
            fallback_to_identifier: bool = False,
        ) -> t.Optional[Expression]:
            # MySQL BINARY keyword handling (illustrative)
            if self._match(TokenType.BINARY, advance=False):
                # Consume BINARY and parse following type, e.g., BINARY INT
                self._match(TokenType.BINARY)
                data_type = self._parse_types(check_func=True, allow_identifiers=False)
                if isinstance(data_type, DataType):
                    # Cast current column/expression to the parsed data type
                    return Cast(this=self._parse_column(), to=data_type)
                # If not a valid type, retreat and fall back to super
                # (in a full parser, you might throw or handle differently)
                
            # Delegate to base implementation with the same flags
            return super()._parse_type(
                parse_interval=parse_interval,
                fallback_to_identifier=fallback_to_identifier,
            )

