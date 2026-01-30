"""
Bug reproduction & verification: STRUCT field name 'interval' parsing issue

This script demonstrates the historical bug and the fixed behavior where
`interval` should be treated as a normal identifier when used as a STRUCT
field name, while still parsing valid INTERVAL expressions correctly.

Dependencies:
- parser.py: Parser class with STRUCT and INTERVAL parsing
- mysql.py: MySQL dialect-specific parser override example
"""

from parser import Parser, StructType, ColumnDef, Identifier, IntervalLiteral
from mysql import MySQL


def simulate_buggy_behavior(sql_fragment: str):
    """
    Simulate the *old* buggy path by intentionally parsing the field name
    with `parse_interval=True` (not something the fixed parser does).
    """
    parser = Parser()
    parser.set_tokens_from_sql(sql_fragment)
    # Manually emulate the old implementation: call _parse_type() directly
    try:
        field_expr = parser._parse_type(parse_interval=True)
        return field_expr
    except Exception as exc:  # pragma: no cover - used for demonstration
        return exc


def demonstrate_bug_and_fix():
    sql = "SELECT CAST(col AS STRUCT<interval: INT>) FROM table"
    field_fragment = "interval: INT"  # isolate struct field for bug simulation

    print("=" * 70)
    print("Bug Reproduction: STRUCT field name 'interval' parsing issue")
    print("=" * 70)
    print()
    print("Input SQL:\n  " + sql)
    print()

    # ---------- BUG simulation (old behavior) ----------
    print("[BUG SIMULATION] Parsing field name with parse_interval=True...")
    buggy = simulate_buggy_behavior(field_fragment)
    print(f"Buggy result: {buggy!r}")
    print("(Expected bug: field name consumed as INTERVAL expression)")
    print()

    # ---------- FIXED behavior: struct parsing ----------
    parser = Parser()
    struct = parser.parse("STRUCT<interval: INT>")
    print("[FIXED] Parsed STRUCT<interval: INT> ->", struct)
    if isinstance(struct, StructType):
        field = struct.fields[0]
        print("  Field name:", field.name)
        print("  Field type:", field.kind)
    print()

    # ---------- Quoted identifier ----------
    struct_q = parser.parse("STRUCT<`interval`: INT>")
    print("[FIXED] Parsed STRUCT<`interval`: INT> ->", struct_q)
    print()

    # ---------- INTERVAL expression still works ----------
    interval_expr = parser.parse("INTERVAL 1 DAY")
    print("[CHECK] Parsed INTERVAL 1 DAY ->", interval_expr)
    print()

    # ---------- MySQL dialect path ----------
    mysql_parser = MySQL.Parser()
    mysql_struct = mysql_parser.parse("STRUCT<interval: INT>")
    print("[DIALECT] MySQL STRUCT<interval: INT> ->", mysql_struct)


if __name__ == "__main__":
    demonstrate_bug_and_fix()
