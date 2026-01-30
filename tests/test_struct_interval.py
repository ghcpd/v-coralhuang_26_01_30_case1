import pytest

from parser import Parser, Identifier, DataType, Interval
from mysql import MySQL


def test_struct_interval_field_unquoted():
    parser = Parser()
    fields = parser.parse_struct_type("STRUCT<interval: INT>")

    assert len(fields) == 1
    assert isinstance(fields[0].this, Identifier)
    assert fields[0].this.name == "interval"
    assert isinstance(fields[0].kind, DataType)
    assert fields[0].kind.name.upper() == "INT"


def test_struct_interval_field_quoted():
    parser = Parser()
    fields = parser.parse_struct_type("STRUCT<`interval`: INT>")

    assert len(fields) == 1
    assert isinstance(fields[0].this, Identifier)
    assert fields[0].this.name == "interval"
    assert isinstance(fields[0].kind, DataType)
    assert fields[0].kind.name.upper() == "INT"


def test_interval_expression_parses():
    parser = Parser()
    interval = parser.parse_interval_expression("INTERVAL '1' DAY")

    assert isinstance(interval, Interval)
    assert interval.value == "1"
    assert interval.unit.upper() == "DAY"


def test_mysql_parser_struct_interval_field():
    parser = MySQL.Parser()
    fields = parser.parse_struct_type("STRUCT<interval: INT>")

    assert len(fields) == 1
    assert isinstance(fields[0].this, Identifier)
    assert fields[0].this.name == "interval"
    assert isinstance(fields[0].kind, DataType)
    assert fields[0].kind.name.upper() == "INT"
