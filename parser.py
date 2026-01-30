"""
Simplified parser.py - Contains only core code related to STRUCT interval field name issue

Problem: When calling _parse_type() in _parse_struct_types method,
'interval' is parsed as INTERVAL keyword instead of field name.
"""

from __future__ import annotations
import re
import typing as t

# Simplified type definitions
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


class Interval(Expression):
    """Interval expression"""
    def __init__(self, value: str, unit: str):
        self.value = value
        self.unit = unit

    def __repr__(self) -> str:
        return f"Interval({self.value} {self.unit})"

class ColumnDef(Expression):
    """Column definition expression"""
    def __init__(self, this: Expression, kind: t.Optional[Expression] = None):
        self.this = this
        self.kind = kind

    def __repr__(self) -> str:
        return f"ColumnDef({self.this}, {self.kind})"


class TokenType:
    """Token types"""
    IDENT = "IDENT"
    COLON = "COLON"
    COMMA = "COMMA"
    LT = "LT"
    GT = "GT"
    STRING = "STRING"
    STRUCT = "STRUCT"
    INTERVAL = "INTERVAL"
    DAY = "DAY"
    INT = "INT"
    BINARY = "BINARY"
    EOF = "EOF"
    # ... other token types


class Token(t.NamedTuple):
    type: str
    text: str


class Parser:
    """
    Simplified Parser class - Demonstrates core issue only
    
    Key methods:
    1. _parse_struct_types: Parse field definitions in STRUCT<field: type>
    2. _parse_type: Parse type or identifier, optionally parse INTERVAL
    3. _parse_interval: Parse INTERVAL expression
    """
    
    def __init__(self):
        self._index = 0
        self._tokens = []
        self.TYPE_TOKENS = {TokenType.INT}

    def _reset(self, sql: str) -> None:
        self._tokens = self._tokenize(sql)
        self._index = 0
    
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
        this = self._parse_struct_field_name()
        self._match(TokenType.COLON)
        field_type = self._parse_type()
        return self._parse_column_def(this, field_type)

    def _parse_struct_field_name(self) -> t.Optional[Expression]:
        """Parse STRUCT field names, allowing keywords like INTERVAL to be identifiers."""
        return self._parse_type(parse_interval=False, fallback_to_identifier=True)
    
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
        
        data_type = self._parse_types(check_func=True, allow_identifiers=False)
        if data_type:
            return data_type
        
        if fallback_to_identifier:
            return self._parse_id_var(allow_keywords=True)
        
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
        if not self._match(TokenType.INTERVAL):
            return None

        value_token = self._expect(TokenType.STRING)
        unit_token = self._expect(TokenType.DAY)
        return Interval(value=value_token.text, unit=unit_token.text)
    
    # ========== Helper Methods (Simplified) ==========
    
    def _parse_id_var(self, allow_keywords: bool = False) -> t.Optional[Identifier]:
        """Parse identifier variable"""
        token = self._peek()
        if token.type == TokenType.IDENT:
            self._advance()
            return Identifier(token.text)
        if allow_keywords and token.type == TokenType.INTERVAL:
            self._advance()
            return Identifier(token.text)
        return None
    
    def _parse_column_def(self, this: Expression, kind: t.Optional[Expression] = None) -> ColumnDef:
        """Parse column definition"""
        return ColumnDef(this, kind)
    
    def _parse_types(self, check_func: bool = False, allow_identifiers: bool = True) -> t.Optional[DataType]:
        """Parse types"""
        if self._match_set(self.TYPE_TOKENS):
            token = self._previous()
            return DataType(token.text)
        return None
    
    def _parse_column(self) -> t.Optional[Expression]:
        """Parse column"""
        return self._parse_id_var()
    
    def _parse_column_ops(self, this: Expression) -> Expression:
        """Parse column operations (e.g., [index], .field, etc.)"""
        return this
    
    def _match(self, token_type: str) -> bool:
        """Match and consume token"""
        return self._match_set({token_type})
    
    def _match_set(self, token_set: set, advance: bool = True) -> bool:
        """Match token set"""
        token = self._peek()
        if token.type in token_set:
            if advance:
                self._advance()
            return True
        return False
    
    def _retreat(self, index: int):
        """Retreat to specified position"""
        self._index = index

    def _peek(self) -> Token:
        return self._tokens[self._index]

    def _previous(self) -> Token:
        return self._tokens[self._index - 1]

    def _advance(self) -> Token:
        token = self._tokens[self._index]
        self._index += 1
        return token

    def _expect(self, token_type: str) -> Token:
        if not self._match(token_type):
            token = self._peek()
            raise ValueError(f"Expected {token_type}, got {token.type} ({token.text})")
        return self._previous()

    def _tokenize(self, sql: str) -> t.List[Token]:
        tokens: t.List[Token] = []
        i = 0
        length = len(sql)
        while i < length:
            ch = sql[i]
            if ch.isspace():
                i += 1
                continue
            if ch == "`":
                end = sql.find("`", i + 1)
                if end == -1:
                    raise ValueError("Unterminated backtick identifier")
                tokens.append(Token(TokenType.IDENT, sql[i + 1:end]))
                i = end + 1
                continue
            if ch == "'":
                end = sql.find("'", i + 1)
                if end == -1:
                    raise ValueError("Unterminated string literal")
                tokens.append(Token(TokenType.STRING, sql[i + 1:end]))
                i = end + 1
                continue
            if ch in {"<", ">", ":", ","}:
                tokens.append(
                    Token(
                        {
                            "<": TokenType.LT,
                            ">": TokenType.GT,
                            ":": TokenType.COLON,
                            ",": TokenType.COMMA,
                        }[ch],
                        ch,
                    )
                )
                i += 1
                continue
            match = re.match(r"[A-Za-z_][A-Za-z0-9_]*", sql[i:])
            if match:
                text = match.group(0)
                upper = text.upper()
                token_type = {
                    "STRUCT": TokenType.STRUCT,
                    "INTERVAL": TokenType.INTERVAL,
                    "INT": TokenType.INT,
                    "DAY": TokenType.DAY,
                    "BINARY": TokenType.BINARY,
                }.get(upper, TokenType.IDENT)
                tokens.append(Token(token_type, text))
                i += len(text)
                continue
            raise ValueError(f"Unexpected character: {ch}")
        tokens.append(Token(TokenType.EOF, ""))
        return tokens

    def parse_struct_type(self, sql: str) -> t.List[ColumnDef]:
        """Parse a STRUCT type definition like STRUCT<field: INT>."""
        self._reset(sql)
        self._expect(TokenType.STRUCT)
        self._expect(TokenType.LT)
        fields: t.List[ColumnDef] = []
        fields.append(t.cast(ColumnDef, self._parse_struct_types()))
        while self._match(TokenType.COMMA):
            fields.append(t.cast(ColumnDef, self._parse_struct_types()))
        self._expect(TokenType.GT)
        return fields

    def parse_interval_expression(self, sql: str) -> Interval:
        """Parse an INTERVAL expression like INTERVAL '1' DAY."""
        self._reset(sql)
        interval = self._parse_interval()
        if not isinstance(interval, Interval):
            raise ValueError("Expected INTERVAL expression")
        return interval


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
