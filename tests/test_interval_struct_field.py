import pytest

from mysql import MySQL
from parser import Identifier, Interval, Parser


def test_struct_allows_unquoted_interval_field_name():
    struct_type = Parser.from_sql("STRUCT<interval: INT>").parse_struct_type()
    field = struct_type.fields[0]

    assert isinstance(field.this, Identifier)
    assert field.this.name == "interval"
    assert field.this.quoted is False
    assert repr(struct_type) == "STRUCT<interval: INT>"


def test_struct_allows_quoted_interval_field_name():
    struct_type = Parser.from_sql("STRUCT<`interval`: INT>").parse_struct_type()
    field = struct_type.fields[0]

    assert isinstance(field.this, Identifier)
    assert field.this.name == "interval"
    assert field.this.quoted is True
    assert repr(struct_type) == "STRUCT<`interval`: INT>"


def test_interval_keyword_parses_as_expression():
    expr = Parser.from_sql("INTERVAL '1' DAY").parse_expression()

    assert isinstance(expr, Interval)
    assert expr.value == "'1'"
    assert expr.unit == "DAY"


def test_interval_can_still_be_identifier_when_not_an_interval_expression():
    # Regression guard: INTERVAL should only parse as an expression when it
    # matches INTERVAL <value> [unit]. Otherwise it should be usable as an
    # identifier in expression position.
    expr = Parser.from_sql("interval").parse_expression()

    assert isinstance(expr, Identifier)
    assert expr.name == "interval"


def test_mysql_dialect_override_path_struct_interval_field_name():
    struct_type = MySQL.Parser.from_sql("STRUCT<interval: INT>").parse_struct_type()
    field = struct_type.fields[0]

    assert isinstance(field.this, Identifier)
    assert field.this.name == "interval"


def test_mysql_dialect_override_path_interval_expression():
    expr = MySQL.Parser.from_sql("INTERVAL '2' DAY").parse_expression()

    assert isinstance(expr, Interval)
    assert expr.value == "'2'"
    assert expr.unit == "DAY"
