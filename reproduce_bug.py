"""Bug reproduction: STRUCT field name 'interval' parsing issue.

Before the fix, parsing `STRUCT<interval: INT>` could accidentally treat
`interval` as the `INTERVAL` keyword in this context.

This repository contains a minimal parser that demonstrates the anomaly
and its fix.
"""

from parser import Parser
from mysql import MySQL


def demonstrate_bug():
    """
    Demonstrates the parsing bug with 'interval' field name in STRUCT
    """
    
    print("=" * 70)
    print("Bug Reproduction: STRUCT field name 'interval' parsing issue")
    print("=" * 70)
    print()
    
    struct_sql = "STRUCT<interval: INT>"
    struct_sql_quoted = "STRUCT<`interval`: INT>"
    interval_expr = "INTERVAL '1' DAY"
    
    print("Input:")
    print(f"  {struct_sql}")
    print(f"  {struct_sql_quoted}")
    print(f"  {interval_expr}")
    print()
    
    print("=" * 70)
    print("Base parser:")
    print("=" * 70)
    base_struct = Parser.from_sql(struct_sql).parse_struct_type()
    base_struct_quoted = Parser.from_sql(struct_sql_quoted).parse_struct_type()
    base_interval = Parser.from_sql(interval_expr).parse_expression()
    print(f"Parsed STRUCT:        {base_struct}")
    print(f"Parsed STRUCT quoted: {base_struct_quoted}")
    print(f"Parsed INTERVAL:      {base_interval}")
    print()

    print("=" * 70)
    print("MySQL dialect parser (override path exercised):")
    print("=" * 70)
    mysql_struct = MySQL.Parser.from_sql(struct_sql).parse_struct_type()
    mysql_interval = MySQL.Parser.from_sql(interval_expr).parse_expression()
    print(f"Parsed STRUCT:   {mysql_struct}")
    print(f"Parsed INTERVAL: {mysql_interval}")
    print()

    print("=" * 70)
    print("Expected outcomes:")
    print("=" * 70)
    print("- `interval` inside STRUCT<...> is a field name (Identifier)")
    print("- `INTERVAL` at expression position parses as an Interval expression")
    print("=" * 70)


if __name__ == "__main__":
    demonstrate_bug() 
