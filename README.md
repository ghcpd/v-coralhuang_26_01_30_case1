# STRUCT field name `interval` parsing anomaly — fix & validation

## 🧭 Overview

In the original parser flow, `STRUCT<interval: INT>` was misparsed because `_parse_struct_types()` called `_parse_type()` with its default `parse_interval=True`. That caused the field name `interval` to be treated as the `INTERVAL` keyword via `_parse_interval()`, yielding an incorrect AST (something like `STRUCT<INTERVAL (:INT)>`) instead of the expected `STRUCT<interval INT>`.

The fix ensures that when parsing a **STRUCT field name**, `interval` is treated as a regular identifier while still preserving correct parsing of **INTERVAL expressions** elsewhere and respecting dialect overrides.

## 🐞 How to reproduce the original issue

```bash
python reproduce_bug.py
```

The script shows the buggy path (when `parse_interval=True` is incorrectly applied to the field name) and the corrected behavior via `parse_struct()`.

## ✅ What changed (summary)

- `parser.py`
  - Added a minimal lexer, token helpers, and AST nodes for demonstration/testing.
  - **Fixed** `_parse_struct_types()` to parse the **field name** with `parse_interval=False` and `fallback_to_identifier=True`.
  - `_parse_column_def()` now parses the field **type** with `parse_interval=True` (so valid `INTERVAL` expressions/types still work).
  - Added `parse_struct(...)` and `parse_interval_expr(...)` entrypoints for tests.
- `mysql.py`
  - Implemented `MySQL.Parser` inheriting `Parser` and forwarding `_parse_type(...)` with the same signature/flags to avoid regressions in dialect overrides.
- `reproduce_bug.py`
  - Updated to demonstrate both the original misparse and the fixed behavior, including backtick-quoted field names and `INTERVAL` expressions.

## 🔧 Running the reproduction script

```bash
python reproduce_bug.py
```

Expected output highlights:
- ✅ `STRUCT<interval: INT>` parses to a `StructType` with a `ColumnDef(this=Identifier('interval'), col_type=DataType('INT'))`
- ✅ `STRUCT<`interval`: INT>` also parses correctly
- ✅ `INTERVAL '1' DAY` still parses to `IntervalExpr(value='1', unit='DAY')`
- ✅ MySQL dialect parser (`MySQL.Parser`) respects the fix

## 🧪 Automated tests

### Requirements
- Python 3.8+ (tested up to 3.12)

### One-click test runner (cross-platform)

```bash
# Unix/macOS
python run_tests
# or
./run_tests  # if executable bit set

# Windows (PowerShell or CMD)
python run_tests
# or
run_tests.bat
```

What `run_tests` does:
1. Creates/reuses `.venv` in the project root
2. Upgrades `pip`
3. Installs dependencies from `requirements.txt`
4. Runs all tests with `pytest -q`

### Direct pytest invocation (if you already manage env)

```bash
pip install -r requirements.txt
pytest -q
```

### Test coverage
- `STRUCT<interval: INT>` unquoted field name
- `STRUCT<`interval`: INT>` backtick-quoted field name
- `INTERVAL '1' DAY` and `INTERVAL 5 DAY` keyword expressions
- Dialect path via `MySQL.Parser`

## 🛠️ Files of interest

- `parser.py` — core parsing logic, fix applied in `_parse_struct_types`
- `mysql.py` — dialect override example with `_parse_type` signature preserved
- `reproduce_bug.py` — demonstrates the bug and the fix
- `tests/test_struct_interval.py` — pytest coverage for the scenarios above
- `run_tests`, `run_tests.bat` — one-click cross-platform test runner
- `requirements.txt` — test dependency (`pytest`)

## 📌 Notes on compatibility & semantics

- The fix is **localized** to the STRUCT field-name context: only the field-name parse disables `parse_interval`; the field **type** still parses with `parse_interval=True` to preserve valid `INTERVAL` parsing.
- Dialect overrides (e.g., MySQL) must retain the `_parse_type(parse_interval=..., fallback_to_identifier=...)` signature and propagate flags to `super()` to avoid reintroducing the bug.
- Backtick-quoted identifiers remain supported and bypass keyword interpretation by design.

## 🚀 Quick check

After running `python run_tests`, you should see all tests passing. If any test fails, the script returns a non-zero exit code, making it CI-friendly.
