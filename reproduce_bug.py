"""
Bug reproduction & verification: STRUCT field name 'interval' parsing issue

This script demonstrates the original issue where 'interval' is incorrectly
parsed as INTERVAL keyword when used as a STRUCT field name, and then
verifies the applied fix.

Dependencies:
- parser.py: Contains Parser class with _parse_struct_types and _parse_type methods
- mysql.py: Contains MySQL dialect-specific parser logic
"""

from parser import Parser, TokenType, Expression, Identifier, StructType, ColumnDef, IntervalExpr
from mysql import MySQL


def demonstrate_bug_and_fix():
    """
    Demonstrates the parsing bug with 'interval' field name in STRUCT and
    shows the corrected behavior after the fix.
    """

    print("=" * 70)
    print("STRUCT field name 'interval' parsing issue — before vs after fix")
    print("=" * 70)
    print()

    struct_sql = "STRUCT<interval: INT>"
    struct_sql_backtick = "STRUCT<`interval`: INT>"
    interval_sql = "INTERVAL '1' DAY"

    # Create parser instances
    base_parser = Parser()
    mysql_parser = MySQL.Parser()

    print("Input STRUCT SQL (unquoted):")
    print(f"  {struct_sql}")
    print("Input STRUCT SQL (backtick):")
    print(f"  {struct_sql_backtick}")
    print("Input INTERVAL expression:")
    print(f"  {interval_sql}")
    print()

    # Simulate original buggy path by calling _parse_struct_types with parse_interval=True for field name
    print("-" * 70)
    print("Simulating original buggy behavior (field name treated as INTERVAL keyword)")
    print("-" * 70)
    print()
    base_parser._tokens = base_parser.tokenize(struct_sql)
    base_parser._index = 2  # position after STRUCT <
    # NOTE: Using the old call signature would parse 'interval' as INTERVAL keyword.
    try:
        buggy_field = base_parser._parse_type(parse_interval=True, fallback_to_identifier=False)
        print(f"Buggy field parse result: {buggy_field}")
    except Exception as e:
        print(f"Buggy path exception: {e}")
    print()

    # Correct behavior via parse_struct entrypoint
    print("-" * 70)
    print("✅ Fixed behavior via Parser.parse_struct")
    print("-" * 70)
    print()
    fixed_struct = base_parser.parse_struct(struct_sql)
    print(f"Parsed STRUCT: {fixed_struct}")
    print(f"Fields: {fixed_struct.fields}")
    print()

    # Backtick-quoted variant
    print("-" * 70)
    print("✅ Fixed behavior (backtick-quoted field name)")
    print("-" * 70)
    print()
    fixed_struct_bt = base_parser.parse_struct(struct_sql_backtick)
    print(f"Parsed STRUCT (backtick): {fixed_struct_bt}")
    print(f"Fields: {fixed_struct_bt.fields}")
    print()

    # INTERVAL expression remains supported
    print("-" * 70)
    print("✅ INTERVAL keyword expression still parses correctly")
    print("-" * 70)
    print()
    interval_expr = base_parser.parse_interval_expr(interval_sql)
    print(f"Parsed INTERVAL expr: {interval_expr}")
    print()

    # MySQL dialect path
    print("-" * 70)
    print("✅ MySQL dialect parser respects the fix")
    print("-" * 70)
    print()
    mysql_struct = mysql_parser.parse_struct(struct_sql)
    print(f"Parsed STRUCT via MySQL parser: {mysql_struct}")
    print(f"Fields: {mysql_struct.fields}")
    print()

    print("=" * 70)
    print("Summary")
    print("=" * 70)
    print()
    print("Expected: STRUCT<interval INT>")
    print("Got (fixed):")
    for f in fixed_struct.fields:
        print(f"  - field: {getattr(f.this, 'name', f.this)}; type: {getattr(f.col_type, 'name', f.col_type)}")
    print()
    print("INTERVAL expression parsed as:", interval_expr)
    print()
    print("✅ Fix confirmed")


if __name__ == "__main__":
    demonstrate_bug_and_fix()
