"""
Simplified parser.py - Contains only core code related to STRUCT interval field name issue

Problem: When calling _parse_type() in _parse_struct_types method,
'interval' is parsed as INTERVAL keyword instead of field name.
"""

from __future__ import annotations
import dataclasses
import re
import typing as t

# ==========================================================
# Core AST Node Definitions (simplified)
# ==========================================================

class Expression:
    """Simplified expression base class"""
    pass


@dataclasses.dataclass
class DataType(Expression):
    """Data type expression (e.g., INT, STRUCT<...>)"""
    name: str


@dataclasses.dataclass
class StructType(DataType):
    fields: list

    def __init__(self, fields: list):
        super().__init__(name="STRUCT")
        self.fields = fields


@dataclasses.dataclass
class Identifier(Expression):
    """Identifier expression"""
    name: str

    def __repr__(self) -> str:
        return f"Identifier({self.name!r})"


@dataclasses.dataclass
class IntervalExpr(Expression):
    """INTERVAL expression (e.g., INTERVAL '1' DAY)"""
    value: t.Union[str, int]
    unit: str

    def __repr__(self) -> str:
        return f"IntervalExpr(value={self.value!r}, unit={self.unit!r})"


@dataclasses.dataclass
class ColumnDef(Expression):
    """Column definition expression within STRUCT"""
    this: Expression
    col_type: Expression

    def __repr__(self) -> str:
        return f"ColumnDef(this={self.this!r}, col_type={self.col_type!r})"


# ==========================================================
# Token & Token Types
# ==========================================================

@dataclasses.dataclass
class Token:
    type: str
    value: str

    def __repr__(self) -> str:
        return f"Token({self.type}, {self.value})"


class TokenType:
    """Token types"""
    COLON = "COLON"
    INTERVAL = "INTERVAL"
    INT = "INT"
    IDENTIFIER = "IDENTIFIER"
    LT = "LT"          # <
    GT = "GT"          # >
    COMMA = "COMMA"    # ,
    STRING = "STRING"  # '1'
    INTEGER = "INTEGER"  # 1
    DAY = "DAY"        # DAY unit for INTERVAL
    STRUCT = "STRUCT"


# Map of keyword (upper) to TokenType
KEYWORDS = {
    "INTERVAL": TokenType.INTERVAL,
    "INT": TokenType.INT,
    "DAY": TokenType.DAY,
    "STRUCT": TokenType.STRUCT,
}


# ==========================================================
# Parser Implementation
# ==========================================================

class Parser:
    """
    Simplified Parser class - Demonstrates core issue only

    Key methods:
    1. _parse_struct_types: Parse field definitions in STRUCT<field: type>
    2. _parse_type: Parse type or identifier, optionally parse INTERVAL
    3. _parse_interval: Parse INTERVAL expression
    """

    def __init__(self):
        self._index: int = 0
        self._tokens: list[Token] = []
        self.TYPE_TOKENS = {TokenType.INT}

    # ------------------------------------------------------
    # Public utility entrypoints used by tests/demo
    # ------------------------------------------------------

    def tokenize(self, sql: str) -> list[Token]:
        """Very small lexer for the demonstration use-cases."""
        tokens: list[Token] = []
        i = 0
        sql_len = len(sql)
        while i < sql_len:
            ch = sql[i]
            if ch.isspace():
                i += 1
                continue
            if ch == "<":
                tokens.append(Token(TokenType.LT, ch))
                i += 1
                continue
            if ch == ">":
                tokens.append(Token(TokenType.GT, ch))
                i += 1
                continue
            if ch == ":":
                tokens.append(Token(TokenType.COLON, ch))
                i += 1
                continue
            if ch == ",":
                tokens.append(Token(TokenType.COMMA, ch))
                i += 1
                continue
            if ch in ("'", "\""):
                quote = ch
                i += 1
                start = i
                while i < sql_len and sql[i] != quote:
                    i += 1
                value = sql[start:i]
                tokens.append(Token(TokenType.STRING, value))
                i += 1  # consume closing quote
                continue
            if ch.isdigit():
                start = i
                while i < sql_len and sql[i].isdigit():
                    i += 1
                tokens.append(Token(TokenType.INTEGER, sql[start:i]))
                continue
            if ch == "`":
                # backtick-quoted identifier
                i += 1
                start = i
                while i < sql_len and sql[i] != "`":
                    i += 1
                ident = sql[start:i]
                tokens.append(Token(TokenType.IDENTIFIER, ident))
                i += 1  # consume closing backtick
                continue

            # Identifiers / keywords
            if ch.isalpha() or ch == "_":
                start = i
                while i < sql_len and (sql[i].isalnum() or sql[i] == "_"):
                    i += 1
                word = sql[start:i]
                upper_word = word.upper()
                tok_type = KEYWORDS.get(upper_word, TokenType.IDENTIFIER)
                tokens.append(Token(tok_type, word))
                continue

            raise ValueError(f"Unexpected character '{ch}' at position {i}")

        return tokens

    def parse_struct(self, sql: str) -> StructType:
        """Entry point used by tests: parse a STRUCT<...> type definition."""
        self._tokens = self.tokenize(sql)
        self._index = 0
        self._expect(TokenType.STRUCT)
        self._expect(TokenType.LT)
        fields: list[ColumnDef] = []
        while True:
            coldef = self._parse_struct_types()
            if coldef is None:
                break
            fields.append(coldef)
            if not self._match(TokenType.COMMA):
                break
        self._expect(TokenType.GT)
        return StructType(fields=fields)

    def parse_interval_expr(self, sql: str) -> IntervalExpr:
        """Entry point used by tests: parse a standalone INTERVAL expression."""
        self._tokens = self.tokenize(sql)
        self._index = 0
        expr = self._parse_interval()
        if expr is None:
            raise ValueError("Not an INTERVAL expression")
        return expr

    # ========== Core Problem Code (fixed) ==========

    def _parse_struct_types(self) -> t.Optional[Expression]:
        """
        Parse STRUCT field definitions (e.g., 'interval: INT' in STRUCT<interval: INT>)

        Original problem:
        - Called _parse_type() with default parse_interval=True
        - When field name is 'interval', it's parsed as INTERVAL keyword
        - Generated incorrect AST: STRUCT<INTERVAL (:INT)> instead of STRUCT<interval INT>

        Fix:
        - When parsing a *field name*, disable INTERVAL keyword parsing by passing
          parse_interval=False and allow identifier fallback. Parsing of the field
          *type* still uses parse_interval=True.
        """
        # First parse the field name; INTERVAL should be treated as identifier here.
        this = self._parse_type(parse_interval=False, fallback_to_identifier=True)
        if this is None:
            return None
        self._expect(TokenType.COLON)
        return self._parse_column_def(this)

    def _parse_type(
        self,
        parse_interval: bool = True,
        fallback_to_identifier: bool = False,
    ) -> t.Optional[Expression]:
        """
        Parse type expression or identifier

        When parse_interval=True (default), encountering 'interval' token calls _parse_interval().
        In STRUCT<interval: INT>, 'interval' should be parsed as a field *identifier*,
        so callers in that context must pass parse_interval=False.
        """
        # INTERVAL expression handling (only when allowed in this context)
        interval = parse_interval and self._parse_interval()
        if interval:
            return self._parse_column_ops(interval)

        # Try parsing a data type (e.g., INT)
        data_type = self._parse_types(check_func=True, allow_identifiers=False)
        if data_type:
            return self._parse_column_ops(data_type)

        if fallback_to_identifier:
            # When parse_interval is False, permit INTERVAL token to be treated as an identifier
            allowed_keywords = {TokenType.INTERVAL} if not parse_interval else set()
            ident = self._parse_id_var(allow_keywords=allowed_keywords)
            if ident:
                return ident

        this = self._parse_column()
        return this and self._parse_column_ops(this)

    def _parse_interval(self) -> t.Optional[Expression]:
        """
        Parse INTERVAL expression (very simplified):
            INTERVAL <string|integer> <unit>
        Example: INTERVAL '1' DAY
        """
        if not self._match(TokenType.INTERVAL):
            return None
        # value
        if self._match(TokenType.STRING):
            value = self._last().value
        elif self._match(TokenType.INTEGER):
            value = int(self._last().value)
        else:
            raise ValueError("Expected STRING or INTEGER after INTERVAL")

        # unit (identifier/keyword, e.g., DAY)
        if self._match(TokenType.DAY):
            unit_token = self._last()
        elif self._match(TokenType.IDENTIFIER):
            unit_token = self._last()
        else:
            raise ValueError("Expected interval unit after INTERVAL value")

        return IntervalExpr(value=value, unit=unit_token.value.upper())

    # ========== Helper Methods (Simplified) ==========

    def _parse_id_var(
        self,
        allow_keywords: t.Set[str] | None = None,
    ) -> t.Optional[Identifier]:
        """Parse identifier variable, optionally allowing certain keyword tokens as identifiers."""
        allow_keywords = allow_keywords or set()
        current = self._current()
        if current and current.type == TokenType.IDENTIFIER:
            self._advance()
            return Identifier(self._last().value)
        if current and current.type in allow_keywords:
            self._advance()
            return Identifier(self._last().value)
        return None

    def _parse_column_def(self, this: Expression) -> ColumnDef:
        """Parse column definition: <field>: <type>"""
        col_type = self._parse_type(parse_interval=True, fallback_to_identifier=False)
        if col_type is None:
            raise ValueError("Expected a column type after colon")
        return ColumnDef(this=this, col_type=col_type)

    def _parse_types(
        self,
        check_func: bool = False,
        allow_identifiers: bool = True,
    ) -> t.Optional[DataType]:
        """Parse types (simplified to handle only INT for this demo)."""
        current = self._current()
        if current and current.type in self.TYPE_TOKENS:
            self._advance()
            return DataType(name=current.value.upper())
        if allow_identifiers and current and current.type == TokenType.IDENTIFIER:
            self._advance()
            return DataType(name=current.value)
        return None

    def _parse_column(self) -> t.Optional[Expression]:
        """Parse column (simplified to identifier or type-as-identifier)."""
        # Try a type token as column (e.g., INT used as identifier in some contexts)
        current = self._current()
        if current and current.type == TokenType.IDENTIFIER:
            self._advance()
            return Identifier(current.value)
        if current and current.type in self.TYPE_TOKENS:
            self._advance()
            return Identifier(current.value)
        return None

    def _parse_column_ops(self, this: Expression) -> Expression:
        """Parse column operations (e.g., [index], .field, etc.) - noop here."""
        return this

    # ---------------- Token stream helpers ----------------
    def _current(self) -> t.Optional[Token]:
        if 0 <= self._index < len(self._tokens):
            return self._tokens[self._index]
        return None

    def _advance(self) -> t.Optional[Token]:
        tok = self._current()
        if tok is not None:
            self._index += 1
        return tok

    def _last(self) -> Token:
        return self._tokens[self._index - 1]

    def _match(self, token_type: str, advance: bool = True) -> bool:
        """Match and consume token of a given type."""
        current = self._current()
        if current and current.type == token_type:
            if advance:
                self._advance()
            return True
        return False

    def _expect(self, token_type: str) -> Token:
        if not self._match(token_type):
            current = self._current()
            raise ValueError(f"Expected {token_type}, got {current}")
        return self._last()

    def _match_set(self, token_set: set, advance: bool = True) -> bool:
        current = self._current()
        if current and current.type in token_set:
            if advance:
                self._advance()
            return True
        return False

    def _retreat(self, index: int):
        """Retreat to specified position"""
        self._index = index


# ========== Problem Summary ==========
"""
Core Problem:
1. _parse_struct_types calls _parse_type() with default parameters
2. _parse_type defaults to parse_interval=True
3. When field name is 'interval', _parse_interval() is called
4. Result: 'interval' is parsed as INTERVAL keyword instead of field name

Impact (now fixed in _parse_struct_types):
- Input: STRUCT<interval: INT>
- Output (previously): STRUCT<INTERVAL (:INT)>  <- Wrong
- Output (now): STRUCT<interval INT>

Workaround (no longer required):
Use backticks: STRUCT<`interval`: INT>
"""
