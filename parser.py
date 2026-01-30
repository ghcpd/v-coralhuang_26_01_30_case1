"""
Simplified parser.py - Contains only core code related to STRUCT interval field name issue

Problem: When calling _parse_type() in _parse_struct_types method,
'interval' is parsed as INTERVAL keyword instead of field name.
"""

from __future__ import annotations

import re
import typing as t
from dataclasses import dataclass

class Expression:
    """Simplified expression base class."""


@dataclass(frozen=True)
class DataType(Expression):
    """Data type expression."""

    name: str

    def __repr__(self) -> str:
        return self.name


@dataclass(frozen=True)
class Identifier(Expression):
    """Identifier expression."""

    name: str
    quoted: bool = False

    def __repr__(self) -> str:
        return f"`{self.name}`" if self.quoted else self.name


@dataclass(frozen=True)
class Interval(Expression):
    """INTERVAL expression."""

    value: str
    unit: t.Optional[str] = None

    def __repr__(self) -> str:
        if self.unit:
            return f"INTERVAL {self.value} {self.unit}"
        return f"INTERVAL {self.value}"


@dataclass(frozen=True)
class ColumnDef(Expression):
    """STRUCT field definition: <name: type>."""

    this: Expression
    kind: t.Optional[DataType] = None

    def __repr__(self) -> str:
        if self.kind is None:
            return f"{self.this}"
        return f"{self.this}: {self.kind}"


@dataclass(frozen=True)
class StructType(Expression):
    fields: t.Tuple[ColumnDef, ...]

    def __repr__(self) -> str:
        inner = ", ".join(repr(f) for f in self.fields)
        return f"STRUCT<{inner}>"


@dataclass(frozen=True)
class Token:
    token_type: str
    text: str
    quoted: bool = False


class TokenType:
    """Token types"""
    COLON = "COLON"
    INTERVAL = "INTERVAL"
    INT = "INT"
    STRUCT = "STRUCT"
    IDENTIFIER = "IDENTIFIER"
    STRING = "STRING"
    LT = "LT"
    GT = "GT"
    COMMA = "COMMA"
    # ... other token types


_WORD_RE = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")


def tokenize(sql: str) -> t.List[Token]:
    tokens: t.List[Token] = []
    i = 0
    while i < len(sql):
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

        if ch == "`":
            end = sql.find("`", i + 1)
            if end == -1:
                raise ValueError("Unterminated backtick identifier")
            ident = sql[i + 1 : end]
            tokens.append(Token(TokenType.IDENTIFIER, ident, quoted=True))
            i = end + 1
            continue

        if ch == "'":
            end = sql.find("'", i + 1)
            if end == -1:
                raise ValueError("Unterminated string literal")
            lit = sql[i : end + 1]
            tokens.append(Token(TokenType.STRING, lit))
            i = end + 1
            continue

        m = _WORD_RE.match(sql, i)
        if m:
            word = m.group(0)
            upper = word.upper()
            if upper == "STRUCT":
                tokens.append(Token(TokenType.STRUCT, word))
            elif upper == "INTERVAL":
                tokens.append(Token(TokenType.INTERVAL, word))
            elif upper == "INT":
                tokens.append(Token(TokenType.INT, word))
            else:
                tokens.append(Token(TokenType.IDENTIFIER, word))
            i = m.end()
            continue

        raise ValueError(f"Unexpected character at {i}: {ch!r}")

    return tokens


class Parser:
    """
    Simplified Parser class - Demonstrates core issue only
    
    Key methods:
    1. _parse_struct_types: Parse field definitions in STRUCT<field: type>
    2. _parse_type: Parse type or identifier, optionally parse INTERVAL
    3. _parse_interval: Parse INTERVAL expression
    """
    
    def __init__(self, sql: str = ""):
        self._index = 0
        self._tokens: t.List[Token] = tokenize(sql) if sql else []
        self.TYPE_TOKENS = {TokenType.INT}

    @classmethod
    def from_sql(cls, sql: str) -> "Parser":
        return cls(sql)

    def parse_struct_type(self) -> StructType:
        if not self._match(TokenType.STRUCT):
            raise ValueError("Expected STRUCT")
        if not self._match(TokenType.LT):
            raise ValueError("Expected <")
        fields: t.List[ColumnDef] = []
        fields.append(t.cast(ColumnDef, self._parse_struct_types()))
        while self._match(TokenType.COMMA):
            fields.append(t.cast(ColumnDef, self._parse_struct_types()))
        if not self._match(TokenType.GT):
            raise ValueError("Expected >")
        return StructType(tuple(fields))

    def parse_expression(self) -> Expression:
        expr = self._parse_type(parse_interval=True, fallback_to_identifier=True)
        if expr is None:
            raise ValueError("Could not parse expression")
        return expr
    
    # ========== Core Problem Code ==========
    
    def _parse_struct_types(self) -> t.Optional[Expression]:
        """
        Parse STRUCT field definitions (e.g., 'interval: INT' in STRUCT<interval: INT>)
        
        Problem:
        - Calling _parse_type() without parameters
        - _parse_type() defaults to parse_interval=True
        - When field name is 'interval', it's parsed as INTERVAL keyword
        - Generates incorrect AST: STRUCT<INTERVAL (:INT)> instead of STRUCT<interval INT>
        """
        # STRUCT field names are identifiers (and many dialects allow keywords
        # here without quoting). We must NOT treat INTERVAL as an interval
        # expression in this syntactic position.
        this = self._parse_struct_field_name() or self._parse_id_var()
        if this is None:
            return None
        if not self._match(TokenType.COLON):
            raise ValueError("Expected ':' after STRUCT field name")
        data_type = self._parse_types(check_func=True, allow_identifiers=False)
        if data_type is None:
            raise ValueError("Expected data type after ':'")
        return self._parse_column_def(this, t.cast(DataType, data_type))

    def _parse_struct_field_name(self) -> t.Optional[Identifier]:
        # Allow keyword/type tokens to be used as field names, unquoted.
        token = self._peek()
        if token is None:
            return None
        if token.token_type in (TokenType.IDENTIFIER, TokenType.INTERVAL, TokenType.INT, TokenType.STRUCT):
            self._advance()
            return Identifier(token.text, quoted=bool(token.quoted))
        return None
    
    def _parse_type(
        self, 
        parse_interval: bool = True,
        fallback_to_identifier: bool = False
    ) -> t.Optional[Expression]:
        """
        Parse type expression or identifier
        
        When parse_interval=True (default), encountering 'interval' token calls _parse_interval().
        This parses it as INTERVAL <expression> form.
        In STRUCT<interval: INT>, 'interval' should be a field name, not a keyword.
        """
        interval = parse_interval and self._parse_interval()
        if interval:
            return self._parse_column_ops(interval)
        
        index = self._index
        data_type = self._parse_types(check_func=True, allow_identifiers=False)
        
        if data_type:
            self._retreat(index)
        
        if fallback_to_identifier:
            return self._parse_id_var_token(allow_keywords=True, allow_types=True)
        
        this = self._parse_column()
        return this and self._parse_column_ops(this)
    
    def _parse_interval(self) -> t.Optional[Expression]:
        """
        Parse INTERVAL expression
        
        Example: INTERVAL '1' DAY
        
        In STRUCT<interval: INT>, when parsing field name 'interval',
        this method is called, treating 'interval' as INTERVAL keyword.
        This generates incorrect structure like INTERVAL (:INT).
        """
        # Only parse INTERVAL as an expression when it is followed by a valid value.
        # Otherwise allow callers to treat it as an identifier (e.g., column name).
        token = self._peek()
        if token is None or token.token_type != TokenType.INTERVAL:
            return None
        next_token = self._tokens[self._index + 1] if (self._index + 1) < len(self._tokens) else None
        if next_token is None or next_token.token_type not in (TokenType.STRING, TokenType.IDENTIFIER):
            return None

        self._advance()  # consume INTERVAL
        value_token = self._peek()
        self._advance()  # consume value
        unit: t.Optional[str] = None
        unit_token = self._peek()
        if unit_token is not None and unit_token.token_type in (TokenType.IDENTIFIER,):
            unit = unit_token.text
            self._advance()
        return Interval(value=value_token.text, unit=unit)
    
    # ========== Helper Methods (Simplified) ==========
    
    def _parse_id_var(self) -> t.Optional[Identifier]:
        """Parse identifier variable."""
        return self._parse_id_var_token(allow_keywords=False, allow_types=False)

    def _parse_id_var_token(self, allow_keywords: bool = False, allow_types: bool = False) -> t.Optional[Identifier]:
        token = self._peek()
        if token is None:
            return None

        if token.token_type == TokenType.IDENTIFIER:
            self._advance()
            return Identifier(token.text, quoted=bool(token.quoted))

        if allow_keywords and token.token_type == TokenType.INTERVAL:
            self._advance()
            return Identifier(token.text)

        if allow_types and token.token_type in self.TYPE_TOKENS:
            self._advance()
            return Identifier(token.text)

        return None
    
    def _parse_column_def(self, this: Expression, kind: t.Optional[DataType] = None) -> ColumnDef:
        """Parse column definition"""
        return ColumnDef(this=this, kind=kind)
    
    def _parse_types(self, check_func: bool = False, allow_identifiers: bool = True) -> t.Optional[DataType]:
        """Parse types"""
        token = self._peek()
        if token is None:
            return None
        if token.token_type in self.TYPE_TOKENS:
            self._advance()
            return DataType(token.text.upper())
        if allow_identifiers and token.token_type == TokenType.IDENTIFIER:
            self._advance()
            return DataType(token.text)
        return None
    
    def _parse_column(self) -> t.Optional[Expression]:
        """Parse column"""
        return self._parse_id_var_token(allow_keywords=True, allow_types=False)
    
    def _parse_column_ops(self, this: Expression) -> Expression:
        """Parse column operations (e.g., [index], .field, etc.)"""
        return this
    
    def _match(self, token_type: str) -> bool:
        """Match and consume token"""
        token = self._peek()
        if token is None or token.token_type != token_type:
            return False
        self._advance()
        return True
    
    def _match_set(self, token_set: set, advance: bool = True) -> bool:
        """Match token set"""
        token = self._peek()
        if token is None or token.token_type not in token_set:
            return False
        if advance:
            self._advance()
        return True
    
    def _retreat(self, index: int):
        """Retreat to specified position"""
        self._index = index

    def _peek(self) -> t.Optional[Token]:
        if self._index >= len(self._tokens):
            return None
        return self._tokens[self._index]

    def _advance(self) -> None:
        self._index += 1


# ========== Problem Summary ==========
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
