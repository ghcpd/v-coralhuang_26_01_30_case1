"""
Simplified parser.py - Core code related to STRUCT interval field name issue

Fix implemented:
- In _parse_struct_types, call _parse_type(parse_interval=False, fallback_to_identifier=True)
  so 'interval' is treated as a normal identifier when used as a struct field name.
- Keep INTERVAL keyword parsing intact via _parse_interval when appropriate.
"""

from __future__ import annotations
import typing as t
from dataclasses import dataclass

# ========== AST Nodes ==========
class Expression:
    """Simplified expression base class"""
    pass


class DataType(Expression):
    """Data type expression"""

    def __init__(self, name: str):
        self.name = name

    def __repr__(self) -> str:
        return f"DataType({self.name})"


class Identifier(Expression):
    """Identifier expression"""

    def __init__(self, name: str):
        self.name = name

    def __repr__(self) -> str:
        return f"Identifier({self.name})"


class ColumnDef(Expression):
    """Column definition expression"""

    def __init__(self, this: Expression, kind: t.Optional[Expression] = None):
        self.this = this  # field name
        self.kind = kind  # field type

    def __repr__(self) -> str:
        return f"ColumnDef(this={self.this}, kind={self.kind})"


class Interval(Expression):
    """INTERVAL literal expression"""

    def __init__(self, value: str, unit: str):
        self.value = value
        self.unit = unit

    def __repr__(self) -> str:
        return f"Interval(value={self.value}, unit={self.unit})"


# ========== Token Types / Token ==========
class TokenType:
    """Token types"""

    COLON = "COLON"
    INTERVAL = "INTERVAL"
    INT = "INT"
    IDENTIFIER = "IDENTIFIER"
    BACKTICK_IDENTIFIER = "BACKTICK_IDENTIFIER"
    STRING = "STRING"
    DAY = "DAY"


@dataclass
class Token:
    token_type: str
    text: str


# ========== Parser ==========
class Parser:
    """
    Simplified Parser class - Demonstrates core issue only

    Key methods:
    1. _parse_struct_types: Parse field definitions in STRUCT<field: type>
    2. _parse_type: Parse type or identifier, optionally parse INTERVAL
    3. _parse_interval: Parse INTERVAL expression
    """

    def __init__(self, tokens: t.Optional[t.List[Token]] = None):
        self._index = 0
        self._tokens: t.List[Token] = tokens or []
        self.TYPE_TOKENS = {TokenType.INT}

    # ---------- Token helpers ----------
    def _peek(self) -> t.Optional[Token]:
        if self._index < len(self._tokens):
            return self._tokens[self._index]
        return None

    def _advance(self) -> t.Optional[Token]:
        tok = self._peek()
        if tok:
            self._index += 1
        return tok

    # ---------- Core Fix ----------
    def _parse_struct_types(self) -> t.Optional[Expression]:
        """
        Parse STRUCT field definitions (e.g., 'interval: INT' in STRUCT<interval: INT>)

        Fix: disable INTERVAL keyword parsing for field names; allow identifiers fallback.
        """
        this = self._parse_type(parse_interval=False, fallback_to_identifier=True)
        if this is None:
            return None
        self._match(TokenType.COLON)
        kind = self._parse_type(parse_interval=True, fallback_to_identifier=False)
        return self._parse_column_def(this, kind)

    def _parse_type(
        self,
        parse_interval: bool = True,
        fallback_to_identifier: bool = False,
    ) -> t.Optional[Expression]:
        """Parse type expression or identifier"""
        interval = parse_interval and self._parse_interval()
        if interval:
            return self._parse_column_ops(interval)

        index = self._index
        data_type = self._parse_types(check_func=True, allow_identifiers=False)

        if data_type:
            return data_type

        if fallback_to_identifier:
            return self._parse_id_var()

        this = self._parse_column()
        return this and self._parse_column_ops(this)

    def _parse_interval(self) -> t.Optional[Interval]:
        """Parse INTERVAL expression: INTERVAL '1' DAY"""
        tok = self._peek()
        if tok and tok.token_type == TokenType.INTERVAL:
            self._advance()
            value_tok = self._peek()
            if value_tok and value_tok.token_type == TokenType.STRING:
                self._advance()
                unit_tok = self._peek()
                if unit_tok and unit_tok.token_type in {TokenType.IDENTIFIER, TokenType.DAY}:
                    self._advance()
                    return Interval(value=value_tok.text, unit=unit_tok.text)
        return None

    # ---------- Helper Methods ----------
    def _parse_id_var(self) -> t.Optional[Identifier]:
        tok = self._peek()
        if tok and tok.token_type in {TokenType.IDENTIFIER, TokenType.BACKTICK_IDENTIFIER}:
            self._advance()
            name = tok.text.strip('`')
            return Identifier(name)
        return None

    def _parse_column_def(self, this: Expression, kind: t.Optional[Expression]) -> ColumnDef:
        return ColumnDef(this, kind)

    def _parse_types(
        self,
        check_func: bool = False,
        allow_identifiers: bool = True,
    ) -> t.Optional[DataType]:
        tok = self._peek()
        if tok and (tok.token_type in self.TYPE_TOKENS or (allow_identifiers and tok.token_type == TokenType.IDENTIFIER)):
            self._advance()
            return DataType(tok.text)
        return None

    def _parse_column(self) -> t.Optional[Expression]:
        return self._parse_id_var()

    def _parse_column_ops(self, this: Expression) -> Expression:
        return this

    def _match(self, token_type: str) -> bool:
        tok = self._peek()
        if tok and tok.token_type == token_type:
            self._advance()
            return True
        return False

    def _match_set(self, token_set: set, advance: bool = True) -> bool:
        tok = self._peek()
        if tok and tok.token_type in token_set:
            if advance:
                self._advance()
            return True
        return False

    def _retreat(self, index: int):
        self._index = index

    def set_tokens(self, tokens: t.List[Token]):
        self._tokens = tokens
        self._index = 0


# ========== Problem Summary (original) ==========
"""
Core Problem:
1. _parse_struct_types calls _parse_type() with default parameters
2. _parse_type defaults to parse_interval=True
3. When field name is 'interval', _parse_interval() is called
4. Result: 'interval' is parsed as INTERVAL keyword instead of field name

Impact:
- Input: STRUCT<interval: INT>
- Output: STRUCT<INTERVAL (:INT)>  <- Wrong
- Expected: STRUCT<interval INT>

Workaround:
Use backticks: STRUCT<`interval`: INT>
"""
