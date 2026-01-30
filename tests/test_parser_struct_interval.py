import pytest

from parser import Parser, StructType, DataType, Identifier, IntervalLiteral
from mysql import MySQL


def test_struct_field_interval_unquoted_is_identifier_not_interval_keyword():
    parser = Parser()
    expr = parser.parse("STRUCT<interval: INT>")
    assert isinstance(expr, StructType)
    assert len(expr.fields) == 1
    field = expr.fields[0]
    assert isinstance(field.name, Identifier)
    assert field.name.name == "interval"
    assert isinstance(field.kind, DataType)
    assert field.kind.name == "INT"


def test_struct_field_interval_quoted_with_backticks():
    parser = Parser()
    expr = parser.parse("STRUCT<`interval`: INT>")
    assert isinstance(expr, StructType)
    field = expr.fields[0]
    assert field.name.name == "interval"
    assert isinstance(field.kind, DataType)
    assert field.kind.name == "INT"


def test_interval_keyword_expression_still_parses():
    parser = Parser()
    expr = parser.parse("INTERVAL 1 DAY")
    assert isinstance(expr, IntervalLiteral)
    assert expr.value == 1
    assert expr.unit == "DAY"


def test_struct_field_name_parsed_without_interval_flag():
    parser = Parser()
    parser.set_tokens_from_sql("interval: INT")
    field = parser._parse_struct_types()
    assert field is not None
    assert field.name.name == "interval"
    assert isinstance(field.kind, DataType)


def test_buggy_path_would_parse_interval_keyword():
    parser = Parser()
    parser.set_tokens_from_sql("interval: INT")
    # Simulate old behavior: parse_interval=True when reading field name
    interval_expr = parser._parse_type(parse_interval=True)
    assert isinstance(interval_expr, IntervalLiteral)


def test_mysql_dialect_struct_field_interval():
    mysql_parser = MySQL.Parser()
    expr = mysql_parser.parse("STRUCT<interval: INT>")
    assert isinstance(expr, StructType)
    field = expr.fields[0]
    assert field.name.name == "interval"
    assert isinstance(field.kind, DataType)


def test_mysql_parse_type_signature_accepts_flags():
    mysql_parser = MySQL.Parser()
    # Ensure overriding method supports flags without raising
    mysql_parser.set_tokens_from_sql("interval: INT")
    result = mysql_parser._parse_type(parse_interval=False, fallback_to_identifier=True)
    assert isinstance(result, Identifier)
