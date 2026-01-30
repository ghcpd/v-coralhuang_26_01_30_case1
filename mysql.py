"""
MySQL dialect parser - shows dialect-specific overrides

The MySQL dialect can override base parser methods to handle
MySQL-specific syntax. When overriding _parse_type, ensure
the signature matches the base class.
"""

from __future__ import annotations
import typing as t


class MySQL:
    """MySQL dialect"""
    
    class Parser:
        """MySQL-specific parser overrides"""
        
        def _parse_type(
            self, 
            parse_interval: bool = True,
            fallback_to_identifier: bool = False
        ) -> t.Optional[object]:
            """
            MySQL-specific type parsing
            
            Important: When overriding _parse_type in dialects, maintain
            the same signature as the base class to ensure consistent behavior.
            
            This includes the parse_interval parameter which controls whether
            'interval' tokens are parsed as INTERVAL keywords or identifiers.
            """
            # MySQL BINARY keyword handling
            # if self._match(TokenType.BINARY, advance=False):
            #     data_type = self._parse_types(check_func=True, allow_identifiers=False)
            #     if isinstance(data_type, DataType):
            #         return Cast(this=self._parse_column(), to=data_type)
            
            # Call base implementation with same parameters
            # return super()._parse_type(parse_interval=parse_interval, fallback_to_identifier=fallback_to_identifier)
            pass
