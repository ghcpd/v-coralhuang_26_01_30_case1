# STRUCT field name `interval` parsing anomaly — analysis & fix

## 🐞 Observed issue
- Parsing `STRUCT<interval: INT>` incorrectly treated `interval` as the **`INTERVAL` keyword** instead of a field name.
- Root cause: `_parse_struct_types()` invoked `_parse_type()` with its default `parse_interval=True`, so `_parse_interval()` consumed the `interval` token.
- Impacted output shape: produced something akin to `STRUCT<INTERVAL (:INT)>` instead of `STRUCT<interval INT>`.
- Workaround before fix: quote the field name (e.g., ``STRUCT<`interval`: INT>``).

## ✅ Fix summary
- STRUCT field **names** are now parsed with `parse_interval=False` and allow keywords-as-identifiers in that position.
- INTERVAL expressions remain supported elsewhere (e.g., `INTERVAL 1 DAY`).
- Dialect overrides (e.g., `MySQL.Parser._parse_type`) preserve the same signature/flags and inherit the fix.

## 🔧 How to reproduce & verify

### 1) Run the reproduction script
```bash
python reproduce_bug.py
```
You should see:
- A **bug simulation** section showing how the old logic would mis-parse `interval`
- A **fixed** section showing correct parsing for:
  - `STRUCT<interval: INT>`
  - ``STRUCT<`interval`: INT>``
  - `INTERVAL 1 DAY`
  - MySQL dialect path

### 2) Run the one-click test script
```bash
python run_tests
```
This will:
1) Create a `.venv` virtual environment (if absent)
2) Install `pytest`
3) Execute the automated tests

Exit code is **0** on success, non-zero on failure (cross-platform: Windows/macOS/Linux).

## 🧪 Automated tests (pytest)
Tests live in `tests/` and cover:
- Unquoted `interval` as STRUCT field name
- Quoted (backtick) `interval` field name
- Normal `INTERVAL` expression parsing (`INTERVAL 1 DAY`)
- Direct `_parse_struct_types` behavior in struct context
- Simulated *buggy path* to document the historical issue
- MySQL dialect parsing path honoring the fix and accepting `_parse_type` flags

Run manually with:
```bash
python -m pytest -q
```

## 📁 Files of interest
- `parser.py` — Core parsing logic, tokenization, STRUCT and INTERVAL parsing, fix applied
- `mysql.py` — Example dialect override preserving `_parse_type` flags
- `reproduce_bug.py` — Demonstrates bug vs. fix behavior
- `tests/test_parser_struct_interval.py` — Automated test coverage
- `run_tests` — One-click cross-platform test runner

## 📦 Requirements
- Python 3.8+ (recommended)
- No external deps beyond `pytest` for tests (installed by `run_tests`)

## 🔍 Notes on design
- We deliberately **disable interval parsing** when reading STRUCT field names to avoid keyword capture.
- Keywords are allowed **as identifiers** in that specific position to permit fields named `interval` (and similar).
- Interval parsing remains intact in expression contexts via `_parse_interval()`.
- MySQL dialect sample override (`_parse_type`) preserves `parse_interval` / `fallback_to_identifier` flags to avoid regressions.
