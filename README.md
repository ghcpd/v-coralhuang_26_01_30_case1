# STRUCT Field Name `interval` Parsing Fix

## Overview

This repository contains a fix for a parsing anomaly where the identifier `interval` is incorrectly treated as an `INTERVAL` keyword when used as a STRUCT field name.

## The Issue

When parsing SQL with STRUCT types like:

```sql
STRUCT<interval: INT>
```

The parser incorrectly interprets `interval` as the `INTERVAL` keyword instead of treating it as a regular field name identifier. This results in malformed AST structures.

### Root Cause

In [parser.py](parser.py#L68-L71), the `_parse_struct_types()` method calls `_parse_type()` without specifying the `parse_interval` parameter, which defaults to `True`. This causes the parser to attempt INTERVAL keyword parsing when it encounters the token `interval`, even though in this context it should be treated as a field name.

```python
# Before (incorrect):
def _parse_struct_types(self):
    this = self._parse_type() or self._parse_id_var()  # parse_interval defaults to True
    self._match(TokenType.COLON)
    return self._parse_column_def(this)
```

## The Fix

The fix explicitly sets `parse_interval=False` when parsing STRUCT field names:

```python
# After (correct):
def _parse_struct_types(self):
    this = self._parse_type(parse_interval=False) or self._parse_id_var()
    self._match(TokenType.COLON)
    return self._parse_column_def(this)
```

This ensures that:
- ✅ `interval` is treated as a normal identifier in STRUCT field contexts
- ✅ `INTERVAL` expressions continue to work correctly in other contexts
- ✅ Dialect-specific overrides (like MySQL) maintain consistent behavior

## Files

- **parser.py** - Core parser with the fix applied to `_parse_struct_types()`
- **mysql.py** - MySQL dialect showing proper parameter forwarding in overrides
- **reproduce_bug.py** - Demonstrates the issue and validates the fix
- **test_interval_parsing.py** - Comprehensive test suite with 15+ test cases
- **run_tests.py** - One-click test runner (cross-platform)
- **run_tests.sh** - Unix/Linux/macOS wrapper script
- **run_tests.bat** - Windows wrapper script

## Requirements

- Python 3.6 or higher
- No external dependencies required

## Quick Start

### 1. Reproduce the Bug (Before Fix)

To see the original issue documented:

```bash
python reproduce_bug.py
```

This script demonstrates how `interval` was being parsed incorrectly.

### 2. Run All Tests (After Fix)

#### Option A: Using Python directly

```bash
python run_tests.py
```

#### Option B: Using platform-specific scripts

**On Windows:**
```cmd
run_tests.bat
```

**On Linux/macOS:**
```bash
chmod +x run_tests.sh
./run_tests.sh
```

### 3. Run Tests Only

To run just the automated test suite:

```bash
python test_interval_parsing.py
```

## Test Coverage

The test suite includes:

1. **Core functionality tests**
   - `interval` as STRUCT field name (unquoted)
   - Parse type with interval parsing disabled
   - Parse type with interval parsing enabled
   - Valid INTERVAL keyword expressions

2. **Dialect-specific tests**
   - MySQL parser signature validation
   - Parameter forwarding in dialect overrides

3. **Edge cases**
   - Multiple STRUCT fields including `interval`
   - Parameter combinations for `_parse_type()`
   - COLON token matching

4. **Regression prevention**
   - Normal type parsing still works
   - INTERVAL keyword parsing remains functional
   - Column definition parsing unchanged

## What Changed

### parser.py

**Modified method**: `_parse_struct_types()`
- **Line changed**: Changed `_parse_type()` to `_parse_type(parse_interval=False)`
- **Impact**: Prevents `interval` from triggering keyword parsing in STRUCT contexts

### mysql.py

**Enhanced**: MySQL.Parser._parse_type()
- **Change**: Added full method signature with `parse_interval` and `fallback_to_identifier` parameters
- **Impact**: Ensures dialect overrides maintain consistent behavior with base parser

## Validation Results

After applying the fix, all tests should pass:

✅ 15+ unit tests covering:
- Core bug fix validation
- Dialect compatibility
- Edge cases
- Regression prevention

## Technical Details

### Parser Method Signature

```python
def _parse_type(
    self, 
    parse_interval: bool = True,
    fallback_to_identifier: bool = False
) -> Optional[Expression]:
```

**Parameters:**
- `parse_interval`: When `True`, attempts to parse `INTERVAL` keyword expressions
- `fallback_to_identifier`: When `True`, falls back to identifier parsing if type parsing fails

### When to Use parse_interval=False

Use `parse_interval=False` when parsing contexts where keywords like `interval` should be treated as identifiers:
- STRUCT field names
- Column names in certain contexts
- User-defined identifiers that happen to match keywords

### Dialect Override Guidelines

When overriding `_parse_type()` in dialect-specific parsers:

1. ✅ **DO** maintain the same signature as the base class
2. ✅ **DO** forward all parameters to the base implementation
3. ✅ **DO** respect the `parse_interval` parameter
4. ❌ **DON'T** change default parameter values

## Exit Codes

The test runner returns:
- `0` - All tests passed successfully
- `1` - Tests failed or errors occurred

## Contributing

When making changes to parser methods:

1. Ensure parameter signatures match across base and dialect classes
2. Add test cases for new functionality
3. Run the full test suite to prevent regressions
4. Update documentation as needed

## License

This code is provided for demonstration and bug fix purposes.

## Support

For issues or questions about this fix, refer to the inline comments in the source code or examine the test cases for usage examples.
