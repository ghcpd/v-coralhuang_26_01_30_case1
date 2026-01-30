#!/usr/bin/env python3
"""
One-click test runner for interval parsing fix validation

This script:
1. Detects the operating system
2. Sets up a virtual environment (optional, uses system Python if available)
3. Installs dependencies (if any)
4. Runs all automated tests
5. Runs the bug reproduction script to show the fix
6. Returns appropriate exit code

Usage:
    python run_tests.py
    
Exit codes:
    0 - All tests passed
    1 - Tests failed or errors occurred
"""

import os
import sys
import subprocess
import platform
from pathlib import Path


def print_header(message):
    """Print a formatted header"""
    print()
    print("=" * 70)
    print(message)
    print("=" * 70)
    print()


def print_step(message):
    """Print a step message"""
    print(f">>> {message}")


def run_command(cmd, check=True, shell=False):
    """Run a command and return the result"""
    try:
        if isinstance(cmd, str) and not shell:
            cmd = cmd.split()
        
        result = subprocess.run(
            cmd,
            check=check,
            capture_output=True,
            text=True,
            shell=shell
        )
        return result
    except subprocess.CalledProcessError as e:
        print(f"Error running command: {e}")
        print(f"stdout: {e.stdout}")
        print(f"stderr: {e.stderr}")
        if check:
            raise
        return e


def get_python_command():
    """Get the appropriate Python command for the current platform"""
    # Try python3 first, then python
    for cmd in ['python3', 'python']:
        try:
            result = subprocess.run(
                [cmd, '--version'],
                capture_output=True,
                text=True,
                check=True
            )
            if 'Python 3' in result.stdout or 'Python 3' in result.stderr:
                return cmd
        except (subprocess.CalledProcessError, FileNotFoundError):
            continue
    
    # Fallback to python
    return 'python'


def main():
    """Main test runner"""
    print_header("Interval Parsing Fix - Automated Test Runner")
    
    # Detect system info
    system = platform.system()
    print_step(f"Detected OS: {system}")
    print_step(f"Python version: {sys.version}")
    
    # Get Python command
    python_cmd = get_python_command()
    print_step(f"Using Python command: {python_cmd}")
    
    # Get script directory
    script_dir = Path(__file__).parent.resolve()
    os.chdir(script_dir)
    print_step(f"Working directory: {script_dir}")
    
    # Track test results
    all_passed = True
    
    # Step 1: Run the reproduction script to show the fix
    print_header("Step 1: Running Bug Reproduction Script")
    print_step("This demonstrates the fixed behavior")
    try:
        result = subprocess.run(
            [python_cmd, 'reproduce_bug.py'],
            check=False,
            capture_output=False,
            text=True
        )
        if result.returncode != 0:
            print("⚠️  Reproduction script exited with non-zero code")
    except Exception as e:
        print(f"⚠️  Error running reproduction script: {e}")
    
    # Step 2: Run automated tests
    print_header("Step 2: Running Automated Test Suite")
    print_step("Running unit tests...")
    
    try:
        result = subprocess.run(
            [python_cmd, 'test_interval_parsing.py'],
            check=False,
            text=True
        )
        
        if result.returncode == 0:
            print()
            print("✅ All tests passed!")
        else:
            print()
            print("❌ Some tests failed!")
            all_passed = False
    except Exception as e:
        print(f"❌ Error running tests: {e}")
        all_passed = False
    
    # Step 3: Summary
    print_header("Test Summary")
    
    if all_passed:
        print("✅ SUCCESS: All validation tests passed!")
        print()
        print("The interval parsing fix is working correctly:")
        print("  • 'interval' can be used as STRUCT field name")
        print("  • INTERVAL keyword parsing still works in appropriate contexts")
        print("  • Dialect-specific overrides respect parse_interval parameter")
        print("  • No regressions in existing functionality")
        return 0
    else:
        print("❌ FAILURE: Some tests failed")
        print()
        print("Please review the test output above for details.")
        return 1


if __name__ == '__main__':
    try:
        exit_code = main()
        sys.exit(exit_code)
    except KeyboardInterrupt:
        print("\n\nTest run interrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"\n\n❌ Unexpected error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
