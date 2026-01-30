# STRUCT field name `interval` parsing anomaly

## Issue
- `STRUCT<interval: INT>` incorrectly parsed `interval` as the `INTERVAL` keyword.
- Root cause: `_parse_struct_types` invoked `_parse_type` with `parse_interval=True`, so `interval` tokens were routed to `_parse_interval`.
- Fix: disable `INTERVAL` parsing when reading struct field names; allow identifier fallback.

## Reproduce
```bash
python reproduce_bug.py
```
Expected output (simplified):
```
Base Parser result: ColumnDef(this=Identifier(interval), kind=DataType(INT))
MySQL Parser result: ColumnDef(this=Identifier(interval), kind=DataType(INT))
INTERVAL result: Interval(value='1', unit=DAY)
```

## Tests
- Pytest suite covers:
  - Struct field named `interval` (unquoted and quoted)
  - `INTERVAL` keyword parsing
  - MySQL dialect override path

Run all tests (one-click):
```bash
python run_tests
```

## Environment
- Python 3.8+
- No external deps beyond `pytest` (installed by `run_tests`)
- Cross-platform (Windows/macOS/Linux)
