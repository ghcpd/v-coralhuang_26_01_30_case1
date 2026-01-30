import pytest
from parser import Parser, TokenType, Token, Identifier, DataType, ColumnDef, Interval
from mysql import MySQL


def t(token_type, text):
    return Token(token_type, text)


def test_struct_field_interval_unquoted():
    tokens = [t(TokenType.IDENTIFIER, 'interval'), t(TokenType.COLON, ':'), t(TokenType.INT, 'INT')]
    parser = Parser(tokens)
    result = parser._parse_struct_types()
    assert isinstance(result, ColumnDef)
    assert isinstance(result.this, Identifier)
    assert result.this.name == 'interval'
    assert isinstance(result.kind, DataType)
    assert result.kind.name == 'INT'


def test_struct_field_interval_quoted():
    tokens = [t(TokenType.BACKTICK_IDENTIFIER, '`interval`'), t(TokenType.COLON, ':'), t(TokenType.INT, 'INT')]
    parser = Parser(tokens)
    result = parser._parse_struct_types()
    assert isinstance(result, ColumnDef)
    assert result.this.name == 'interval'
    assert result.kind.name == 'INT'


def test_interval_keyword_expression():
    tokens = [t(TokenType.INTERVAL, 'INTERVAL'), t(TokenType.STRING, "'1'"), t(TokenType.DAY, 'DAY')]
    parser = Parser(tokens)
    result = parser._parse_type()
    assert isinstance(result, Interval)
    assert result.value == "'1'"
    assert result.unit.upper() == 'DAY'


def test_mysql_parser_struct_interval_field():
    tokens = [t(TokenType.IDENTIFIER, 'interval'), t(TokenType.COLON, ':'), t(TokenType.INT, 'INT')]
    parser = MySQL.Parser(tokens)
    result = parser._parse_struct_types()
    assert isinstance(result, ColumnDef)
    assert result.this.name == 'interval'
    assert result.kind.name == 'INT'
