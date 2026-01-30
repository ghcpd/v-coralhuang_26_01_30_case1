"""
Simplified parser.py - Contains only core code related to STRUCT interval field name issue

Problem: When calling _parse_type() in _parse_struct_types method,
'interval' is parsed as INTERVAL keyword instead of field name.
"""

from __future__ import annotations
import typing as t

# Simplified type definitions
class Expression:
    """Simplified expression base class"""
    pass

class DataType(Expression):
    """Data type expression"""
    pass

class Identifier(Expression):
    """Identifier expression"""
    def __init__(self, name: str):
        self.name = name

class ColumnDef(Expression):
    """Column definition expression"""
    def __init__(self, this: Expression):
        self.this = this


class TokenType:
    """Token types"""
    COLON = "COLON"
    INTERVAL = "INTERVAL"
    INT = "INT"
    # ... other token types


class Parser:
    """
    Simplified Parser class - Demonstrates core issue only
    
    Key methods:
    1. _parse_struct_types: Parse field definitions in STRUCT<field: type>
    2. _parse_type: Parse type or identifier, optionally parse INTERVAL
    3. _parse_interval: Parse INTERVAL expression
    """
    
    def __init__(self):
        self._index = 0
        self._tokens = []
        self.TYPE_TOKENS = {TokenType.INT}
    
    # ========== Core Problem Code ==========
    
    def _parse_struct_types(self) -> t.Optional[Expression]:
        """
        Parse STRUCT field definitions (e.g., 'interval: INT' in STRUCT<interval: INT>)
        
        Fix:
        - Explicitly set parse_interval=False when parsing field names
        - This prevents 'interval' from being parsed as INTERVAL keyword
        - Field names should be treated as identifiers, not keywords
        """
        this = self._parse_type(parse_interval=False) or self._parse_id_var()
        self._match(TokenType.COLON)
        return self._parse_column_def(this)
    
    def _parse_type(
        self, 
        parse_interval: bool = True,
        fallback_to_identifier: bool = False
    ) -> t.Optional[Expression]:
        """
        Parse type expression or identifier
        
        When parse_interval=True (default), encountering 'interval' token calls _parse_interval().
        This parses it as INTERVAL <expression> form.
        In STRUCT<interval: INT>, 'interval' should be a field name, not a keyword.
        """
        interval = parse_interval and self._parse_interval()
        if interval:
            return self._parse_column_ops(interval)
        
        index = self._index
        data_type = self._parse_types(check_func=True, allow_identifiers=False)
        
        if data_type:
            self._retreat(index)
        
        if fallback_to_identifier:
            return self._parse_id_var()
        
        this = self._parse_column()
        return this and self._parse_column_ops(this)
    
    def _parse_interval(self) -> t.Optional[Expression]:
        """
        Parse INTERVAL expression
        
        Example: INTERVAL '1' DAY
        
        In STRUCT<interval: INT>, when parsing field name 'interval',
        this method is called, treating 'interval' as INTERVAL keyword.
        This generates incorrect structure like INTERVAL (:INT).
        """
        return None  # Simplified
    
    # ========== Helper Methods (Simplified) ==========
    
    def _parse_id_var(self) -> t.Optional[Identifier]:
        """Parse identifier variable"""
        # Return a mock identifier for testing
        return Identifier("mock_identifier")
    
    def _parse_column_def(self, this: Expression) -> ColumnDef:
        """Parse column definition"""
        return ColumnDef(this)
    
    def _parse_types(self, check_func: bool = False, allow_identifiers: bool = True) -> t.Optional[DataType]:
        """Parse types"""
        # Return a mock DataType for testing
        return DataType()
    
    def _parse_column(self) -> t.Optional[Expression]:
        """Parse column"""
        # Return a mock Expression for testing
        return Expression()
    
    def _parse_column_ops(self, this: Expression) -> Expression:
        """Parse column operations (e.g., [index], .field, etc.)"""
        return this
    
    def _match(self, token_type: str) -> bool:
        """Match and consume token"""
        return False
    
    def _match_set(self, token_set: set, advance: bool = True) -> bool:
        """Match token set"""
        return False
    
    def _retreat(self, index: int):
        """Retreat to specified position"""
        pass


# ========== Problem Summary ==========
"""
Core Problem:
1. _parse_struct_types calls _parse_type() with default parameters
2. _parse_type defaults to parse_interval=True
3. When field name is 'interval', _parse_interval() is called
4. Result: 'interval' is parsed as INTERVAL keyword instead of field name

Impact:
- Input: STRUCT<interval: INT>
- Output: STRUCT<INTERVAL (:INT)>  <- Wrong
- Expected: STRUCT<interval INT>

Workaround:
Use backticks: STRUCT<`interval`: INT>
"""
