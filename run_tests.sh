#!/bin/bash
# Unix/Linux/macOS test runner script

# Navigate to script directory
cd "$(dirname "$0")"

# Run the Python test script
python3 run_tests.py
exit $?
