import pytest

from parser import Parser, Identifier, DataType, StructType, IntervalExpr
from mysql import MySQL


def test_struct_field_named_interval_unquoted():
    parser = Parser()
    struct = parser.parse_struct("STRUCT<interval: INT>")
    assert isinstance(struct, StructType)
    assert len(struct.fields) == 1
    field = struct.fields[0]
    assert isinstance(field.this, Identifier)
    assert field.this.name == "interval"
    assert isinstance(field.col_type, DataType)
    assert field.col_type.name == "INT"


def test_struct_field_named_interval_backtick():
    parser = Parser()
    struct = parser.parse_struct("STRUCT<`interval`: INT>")
    assert len(struct.fields) == 1
    field = struct.fields[0]
    assert field.this.name == "interval"
    assert field.col_type.name == "INT"


def test_interval_keyword_expression_string_literal():
    parser = Parser()
    expr = parser.parse_interval_expr("INTERVAL '1' DAY")
    assert isinstance(expr, IntervalExpr)
    assert expr.value == "1"  # string literal preserved
    assert expr.unit == "DAY"


def test_interval_keyword_expression_integer_literal():
    parser = Parser()
    expr = parser.parse_interval_expr("INTERVAL 5 DAY")
    assert isinstance(expr, IntervalExpr)
    assert expr.value == 5
    assert expr.unit == "DAY"


def test_mysql_dialect_struct_interval_field():
    parser = MySQL.Parser()
    struct = parser.parse_struct("STRUCT<interval: INT>")
    assert len(struct.fields) == 1
    field = struct.fields[0]
    assert field.this.name == "interval"
    assert field.col_type.name == "INT"
