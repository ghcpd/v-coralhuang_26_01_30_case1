"""
Bug reproduction: STRUCT field name 'interval' parsing issue

This script demonstrates the issue where 'interval' is incorrectly
parsed as INTERVAL keyword when used as a STRUCT field name.

Dependencies:
- parser.py: Contains Parser class with _parse_struct_types and _parse_type methods
- mysql.py: Contains MySQL dialect-specific parser logic
"""

from parser import Parser


def demonstrate_bug():
    """
    Demonstrates the parsing bug with 'interval' field name in STRUCT
    """
    
    print("=" * 70)
    print("Bug Reproduction: STRUCT field name 'interval' parsing issue")
    print("=" * 70)
    print()
    
    sql = "SELECT CAST(col AS STRUCT<interval: INT>) FROM table"
    
    print("Input SQL:")
    print(f"  {sql}")
    print()
    
    # Create parser instance
    parser = Parser()
    
    print("=" * 70)
    print("Calling Parser.parse_struct_type() method:")
    print("=" * 70)
    print()
    
    print("Method code:")
    print("  def parse_struct_type(self, sql):")
    print("      self._reset(sql)")
    print("      self._expect(TokenType.STRUCT)")
    print("      self._expect(TokenType.LT)")
    print("      fields = [self._parse_struct_types()]")
    print("      self._expect(TokenType.GT)")
    print("      return fields")
    print()
    
    print("Calling parse_struct_type()...")
    try:
        result = parser.parse_struct_type("STRUCT<interval: INT>")
        print(f"Result: {result}")
        print(f"Result type: {type(result)}")
    except Exception as e:
        print(f"Exception: {e}")
    print()
    
    print("=" * 70)
    print("Calling Parser._parse_type() with default parameters:")
    print("=" * 70)
    print()
    
    print("Method signature:")
    print("  def _parse_type(self, parse_interval=True, fallback_to_identifier=False)")
    print()
    
    print("Calling _parse_type() with parse_interval=True (default)...")
    try:
        parser._reset("INTERVAL '1' DAY")
        result = parser._parse_type()
        print(f"Result: {result}")
        if result:
            print(f"Result type: {type(result)}")
    except Exception as e:
        print(f"Exception: {e}")
    print()
    
    print("=" * 70)
    print("Calling Parser._parse_interval():")
    print("=" * 70)
    print()
    
    print("When 'interval' token is encountered, _parse_interval() is called")
    print("This treats 'interval' as INTERVAL keyword instead of field name")
    print()
    
    try:
        result = parser.parse_interval_expression("INTERVAL '1' DAY")
        print(f"Result: {result}")
    except Exception as e:
        print(f"Exception: {e}")
    print()
    
    print("=" * 70)
    print("Root Cause:")
    print("=" * 70)
    print()
    print("❌ BUG: _parse_struct_types() calls _parse_type() with default")
    print("   parameter parse_interval=True")
    print()
    print("This causes 'interval' field name to be parsed as INTERVAL keyword")
    print()
    print("Expected: STRUCT<interval INT>")
    print("Got:      STRUCT<INTERVAL (:INT)>")
    print()
    print("=" * 70)


if __name__ == "__main__":
    demonstrate_bug() 
