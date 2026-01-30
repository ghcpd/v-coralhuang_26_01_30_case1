"""
Parser with STRUCT field handling and INTERVAL parsing

This module reproduces and fixes the anomaly where a STRUCT field named
`interval` is incorrectly parsed as an INTERVAL keyword expression rather
than a normal identifier.
"""

from __future__ import annotations

import re
import typing as t
from dataclasses import dataclass

# ===================== Token & AST definitions =====================


class TokenType:
    COLON = "COLON"
    COMMA = "COMMA"
    LT = "LT"
    GT = "GT"
    LPAREN = "LPAREN"
    RPAREN = "RPAREN"
    DOT = "DOT"
    INTERVAL = "INTERVAL"
    STRUCT = "STRUCT"
    CAST = "CAST"
    AS = "AS"
    INT = "INT"
    IDENTIFIER = "IDENTIFIER"
    NUMBER = "NUMBER"
    STRING = "STRING"
    BINARY = "BINARY"  # MySQL dialect example
    DAY = "DAY"  # Interval unit example


KEYWORDS = {
    "INTERVAL": TokenType.INTERVAL,
    "STRUCT": TokenType.STRUCT,
    "CAST": TokenType.CAST,
    "AS": TokenType.AS,
    "INT": TokenType.INT,
    "BINARY": TokenType.BINARY,
    "DAY": TokenType.DAY,
}


@dataclass
class Token:
    type: str
    value: str

    def __repr__(self) -> str:  # pragma: no cover - convenience
        return f"Token(type={self.type}, value={self.value!r})"


class Expression:
    """Base expression node"""

    def _repr_fields(self) -> dict:
        return {}

    def __repr__(self) -> str:  # pragma: no cover - for debugging prints
        fields = ", ".join(f"{k}={v!r}" for k, v in self._repr_fields().items())
        return f"{self.__class__.__name__}({fields})"


class DataType(Expression):
    def __init__(self, name: str):
        self.name = name

    def _repr_fields(self) -> dict:
        return {"name": self.name}


class Identifier(Expression):
    def __init__(self, name: str):
        self.name = name

    def _repr_fields(self) -> dict:
        return {"name": self.name}

    def __eq__(self, other: object) -> bool:
        return isinstance(other, Identifier) and other.name == self.name


class IntervalLiteral(Expression):
    def __init__(self, value: t.Union[str, int], unit: t.Optional[str] = None):
        self.value = value
        self.unit = unit

    def _repr_fields(self) -> dict:
        return {"value": self.value, "unit": self.unit}


class ColumnDef(Expression):
    """Column/field definition"""

    def __init__(self, name: Identifier, kind: Expression):
        self.name = name
        self.kind = kind

    def _repr_fields(self) -> dict:
        return {"name": self.name, "kind": self.kind}


class StructType(Expression):
    def __init__(self, fields: t.List[ColumnDef]):
        self.fields = fields

    def _repr_fields(self) -> dict:
        return {"fields": self.fields}


# ===================== Parser =====================


class Parser:
    """
    Simplified parser with just enough logic to demonstrate:
    - STRUCT field parsing
    - INTERVAL expression parsing
    - Dialect override hooks (e.g., MySQL)

    Key bug (fixed):
    `_parse_struct_types` previously called `_parse_type()` with the default
    `parse_interval=True`, so a field named `interval` was consumed by
    `_parse_interval()` as a keyword expression rather than an identifier.
    """

    TYPE_TOKENS = {TokenType.INT}

    def __init__(self):
        self._tokens: t.List[Token] = []
        self._index: int = 0

    # ---------- Public helpers ----------

    def set_tokens_from_sql(self, sql: str) -> None:
        self._tokens = self._tokenize(sql)
        self._index = 0

    def parse(self, sql: str) -> t.Optional[Expression]:
        self.set_tokens_from_sql(sql)
        return self._parse_expression()

    # ---------- Tokenization ----------

    _TOKEN_REGEX = re.compile(
        r"""
        \s*(
            `[^`]*`              |  # backtick identifiers
            \"[^\"\\]*\"            |  # double-quoted strings
            '[^'\\]*'            |  # single-quoted strings
            [A-Za-z_][A-Za-z0-9_]* |  # identifiers/keywords
            [0-9]+               |  # numbers
            ::                   |  # double colon
            <=|>=|<>|!=          |  # multi-char operators
            [<>,:().]               # single-char punctuation
        )
        """,
        re.VERBOSE,
    )

    def _tokenize(self, sql: str) -> t.List[Token]:
        tokens: t.List[Token] = []
        for match in self._TOKEN_REGEX.finditer(sql):
            lexeme = match.group(1)
            if lexeme.isspace() or lexeme == "":
                continue
            if lexeme.startswith("`") and lexeme.endswith("`"):
                tokens.append(Token(TokenType.IDENTIFIER, lexeme[1:-1]))
            elif lexeme.startswith("'") and lexeme.endswith("'"):
                tokens.append(Token(TokenType.STRING, lexeme[1:-1]))
            elif lexeme.startswith('"') and lexeme.endswith('"'):
                tokens.append(Token(TokenType.STRING, lexeme[1:-1]))
            elif lexeme == "<":
                tokens.append(Token(TokenType.LT, lexeme))
            elif lexeme == ">":
                tokens.append(Token(TokenType.GT, lexeme))
            elif lexeme == ",":
                tokens.append(Token(TokenType.COMMA, lexeme))
            elif lexeme == ":":
                tokens.append(Token(TokenType.COLON, lexeme))
            elif lexeme == "(":
                tokens.append(Token(TokenType.LPAREN, lexeme))
            elif lexeme == ")":
                tokens.append(Token(TokenType.RPAREN, lexeme))
            elif lexeme.isdigit():
                tokens.append(Token(TokenType.NUMBER, lexeme))
            else:
                upper = lexeme.upper()
                token_type = KEYWORDS.get(upper, TokenType.IDENTIFIER)
                tokens.append(Token(token_type, lexeme))
        return tokens

    # ---------- Core parsing ----------

    def _parse_expression(self) -> t.Optional[Expression]:
        # Minimal expression dispatcher
        if self._match(TokenType.INTERVAL, advance=False):
            return self._parse_interval()
        if self._match(TokenType.STRUCT, advance=False):
            return self._parse_struct_type()
        # Fallback: try type or identifier
        return self._parse_type(parse_interval=False, fallback_to_identifier=True)

    def _parse_struct_type(self) -> StructType:
        self._match(TokenType.STRUCT)
        self._match(TokenType.LT)
        fields: t.List[ColumnDef] = []
        while not self._match(TokenType.GT, advance=False):
            field = self._parse_struct_types()
            if field is None:
                raise ValueError("Expected struct field definition")
            fields.append(field)
            if not self._match(TokenType.COMMA):
                break
        if not self._match(TokenType.GT):
            raise ValueError("Expected closing '>' for STRUCT")
        return StructType(fields)

    def _parse_struct_types(self) -> t.Optional[ColumnDef]:
        """
        Parse STRUCT field definitions (e.g., 'interval: INT' in STRUCT<interval: INT>)

        ✅ Fix: parse field *name* with interval parsing disabled so `interval`
        is treated as an identifier, not an INTERVAL expression.
        """
        # Parse field name: allow keywords as identifiers here
        name_expr = self._parse_id_var(allow_keywords=True)
        if name_expr is None:
            # Fallback: allow data-type-like field names for compatibility
            name_expr = self._parse_type(parse_interval=False, fallback_to_identifier=True)
        if name_expr is None or not isinstance(name_expr, Identifier):
            return None
        if not self._match(TokenType.COLON):
            raise ValueError("Expected ':' after struct field name")
        # Parse field type; here INTERVAL keyword should parse as type/expr if intended
        kind_expr = self._parse_type(parse_interval=True, fallback_to_identifier=True)
        if kind_expr is None:
            raise ValueError("Expected field type after ':'")
        return self._parse_column_def(name_expr, kind_expr)

    def _parse_type(
        self,
        parse_interval: bool = True,
        fallback_to_identifier: bool = False,
    ) -> t.Optional[Expression]:
        """
        Parse type expression or identifier.

        NOTE: `parse_interval` defaults to True for general expression contexts.
        Callers parsing identifier positions (e.g., STRUCT field names) should
        pass `parse_interval=False` or parse identifiers directly.
        """
        # Attempt INTERVAL expression first only when explicitly allowed
        interval_expr = parse_interval and self._parse_interval()
        if interval_expr:
            return self._parse_column_ops(interval_expr)

        # Attempt data types
        index = self._index
        data_type = self._parse_types(check_func=True, allow_identifiers=False)
        if data_type:
            return data_type
        self._retreat(index)

        if fallback_to_identifier:
            ident = self._parse_id_var(allow_keywords=True)
            if ident:
                return ident

        this = self._parse_column()
        return this and self._parse_column_ops(this)

    def _parse_interval(self) -> t.Optional[IntervalLiteral]:
        """
        Parse INTERVAL expression, e.g., INTERVAL 1 DAY
        """
        if not self._match(TokenType.INTERVAL):
            return None
        # Value can be number or string
        tok = self._current_token()
        if tok and tok.type in {TokenType.NUMBER, TokenType.STRING}:
            self._advance()
            value = tok.value if tok.type == TokenType.STRING else int(tok.value)
        else:
            # Allow INTERVAL as bare identifier fallback
            value = None
        unit_token = self._current_token()
        unit = None
        if unit_token and unit_token.type in {TokenType.IDENTIFIER, TokenType.DAY}:
            unit = unit_token.value.upper()
            self._advance()
        return IntervalLiteral(value=value, unit=unit)

    # ---------- Helper parsers ----------

    def _parse_id_var(self, allow_keywords: bool = False) -> t.Optional[Identifier]:
        tok = self._current_token()
        if tok is None:
            return None
        token_types = {TokenType.IDENTIFIER}
        if allow_keywords:
            token_types |= set(KEYWORDS.values())
        if tok.type in token_types:
            self._advance()
            return Identifier(tok.value)
        return None

    def _parse_column_def(self, name: Identifier, kind: Expression) -> ColumnDef:
        return ColumnDef(name=name, kind=kind)

    def _parse_types(
        self,
        check_func: bool = False,
        allow_identifiers: bool = True,
    ) -> t.Optional[DataType]:
        tok = self._current_token()
        if tok is None:
            return None
        if tok.type in self.TYPE_TOKENS:
            self._advance()
            return DataType(tok.value.upper())
        if allow_identifiers and tok.type == TokenType.IDENTIFIER:
            self._advance()
            return DataType(tok.value)
        return None

    def _parse_column(self) -> t.Optional[Expression]:
        # For simplicity, treat identifiers as column references here
        return self._parse_id_var(allow_keywords=False)

    def _parse_column_ops(self, this: Expression) -> Expression:
        # Placeholder for column operations (field access, indexing, etc.)
        return this

    # ---------- Token utilities ----------

    def _current_token(self) -> t.Optional[Token]:
        if 0 <= self._index < len(self._tokens):
            return self._tokens[self._index]
        return None

    def _advance(self) -> None:
        self._index += 1

    def _match(self, token_type: str, advance: bool = True) -> bool:
        tok = self._current_token()
        if tok and tok.type == token_type:
            if advance:
                self._advance()
            return True
        return False

    def _match_set(self, token_set: t.Set[str], advance: bool = True) -> bool:
        tok = self._current_token()
        if tok and tok.type in token_set:
            if advance:
                self._advance()
            return True
        return False

    def _retreat(self, index: int) -> None:
        self._index = index


# ===================== Problem Summary (for reference) =====================
"""
Core Problem (before fix):
1. _parse_struct_types called _parse_type() with default parse_interval=True
2. _parse_type prioritized _parse_interval()
3. A field named 'interval' in STRUCT<interval: INT> was parsed as INTERVAL expr
4. Output became STRUCT<INTERVAL (:INT)> instead of STRUCT<interval INT>

Fix highlights:
- Parse STRUCT field *names* with interval parsing disabled
- Allow keywords-as-identifiers in that position
- Keep INTERVAL expressions parsing intact elsewhere
"""
