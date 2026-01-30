"""
Bug reproduction: STRUCT field name 'interval' parsing issue (now fixed)
"""
from parser import Parser, TokenType, Token
from mysql import MySQL

def demonstrate_fix():
    print("=" * 70)
    print("STRUCT field name 'interval' parsing (fixed)")
    print("=" * 70)
    tokens = [
        Token(TokenType.IDENTIFIER, 'interval'),
        Token(TokenType.COLON, ':'),
        Token(TokenType.INT, 'INT'),
    ]
    parser = Parser(tokens)
    result = parser._parse_struct_types()
    print("Base Parser result:", result)
    mysql_parser = MySQL.Parser(tokens)
    result_mysql = mysql_parser._parse_struct_types()
    print("MySQL Parser result:", result_mysql)

    print("\nINTERVAL keyword parsing:")
    interval_tokens = [
        Token(TokenType.INTERVAL, 'INTERVAL'),
        Token(TokenType.STRING, "'1'"),
        Token(TokenType.DAY, 'DAY'),
    ]
    parser.set_tokens(interval_tokens)
    result_interval = parser._parse_type()
    print("INTERVAL result:", result_interval)

if __name__ == '__main__':
    demonstrate_fix()
