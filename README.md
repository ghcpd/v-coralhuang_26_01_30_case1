# STRUCT field name `interval` parsing anomaly

## Summary
When parsing a STRUCT definition like `STRUCT<interval: INT>`, the field name `interval` was incorrectly treated as the `INTERVAL` keyword. This caused STRUCT field parsing to go down the keyword parsing path instead of producing a normal identifier.

The fix ensures STRUCT field names are parsed in a context that allows keywords to behave as identifiers while keeping normal `INTERVAL` expression parsing intact.

## Reproduce the issue
Run the reproduction script:

- Windows:
  - `python reproduce_bug.py`
- macOS/Linux:
  - `python3 reproduce_bug.py`

## Run the one-click test script
The `run_tests` script creates a virtual environment, installs dependencies, and runs all tests.

- Windows:
  - `python run_tests`
- macOS/Linux:
  - `./run_tests` (or `python3 run_tests`)

## Tests
Tests are implemented with `pytest` and cover:
- `interval` as a STRUCT field name (quoted and unquoted)
- normal `INTERVAL` expression parsing
- non-default dialect path (MySQL parser override)

## Requirements
- Python 3.9+
- Internet access to install `pytest` (handled automatically by `run_tests`)
