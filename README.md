# STRUCT field name `interval` parsing anomaly

## Summary

Some SQL grammars allow keywords to appear as **STRUCT field names**.
In the buggy behavior being addressed here, parsing:

```sql
STRUCT<interval: INT>
```
may incorrectly treat `interval` as the `INTERVAL` keyword (starting an interval expression)
*even though this position is a field-name context*, producing an unexpected AST.

This repo contains a small, self-contained parser that demonstrates the issue, the fix,
and automated regression tests.

## Root cause (high level)

- The base parser’s type/expression entrypoint (`_parse_type`) had an `INTERVAL`-parsing path enabled by default.
- STRUCT field definitions were parsed by calling that general entrypoint, so the token `interval` could take the
  keyword path instead of being interpreted as a plain identifier.
- Dialect overrides (e.g. MySQL overriding `_parse_type`) can amplify this if they also route through the same entrypoint.

## Fix (high level)

- Parse STRUCT field names using a dedicated method that treats keyword tokens like `INTERVAL` as valid identifiers
  in that specific syntactic position.
- Make `INTERVAL` parse as an interval expression only when it actually matches the interval-expression shape
  (`INTERVAL <value> [unit]`), so a bare `interval` can still be used as an identifier in expression position.

## Reproduce

Run:

```bash
python reproduce_bug.py
```

You should see output showing:

- `STRUCT<interval: INT>` parses as a STRUCT with a field named `interval`
- `STRUCT<`interval`: INT>` preserves the quoting
- `INTERVAL '1' DAY` parses as an `INTERVAL` expression
- The same behavior through the MySQL dialect parser override path

## Run tests (one click)

This repo includes a one-click script named `run_tests` that:

1. Creates a `.venv` virtual environment (if missing)
2. Installs dependencies from `requirements.txt`
3. Runs `pytest`

### Windows

```powershell
python run_tests
```

If you want to explicitly use the venv interpreter after the first run:

```powershell
.venv\Scripts\python.exe -m pytest -q
```

### macOS / Linux

```bash
python3 run_tests
```

If you prefer `./run_tests`, ensure it is executable (e.g. `chmod +x run_tests`).

## Requirements

- Python 3.11+ (recommended)
- Network access to install `pytest` (declared in `requirements.txt`)
