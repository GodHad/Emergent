"""
Test static manifest files for Iteration 6

Verifies that:
- manifest.json has name='danya & rachel'
- manifest-as-rachel.json has name=ZWS (U+200B)
- manifest-as-danya.json has name=ZWS (U+200B)
"""
import json
import sys
from pathlib import Path

import requests
from dotenv import load_dotenv
import os

# Load frontend .env to get backend URL
load_dotenv(Path(__file__).parent / "frontend" / ".env")
BACKEND_URL = os.environ.get("REACT_APP_BACKEND_URL", "http://localhost:8001")
# Frontend is served from the same domain, just without /api prefix
FRONTEND_URL = BACKEND_URL.replace("/api", "")

print("=" * 70)
print("ITERATION 6 MANIFEST FILES TEST")
print("=" * 70)
print(f"Testing manifests at: {FRONTEND_URL}\n")

tests_run = 0
tests_passed = 0
failures = []

def test_manifest(name, url, expected_name, expected_codepoint=None):
    """Test a manifest file"""
    global tests_run, tests_passed, failures
    tests_run += 1
    
    print(f"🔍 Test {tests_run}: {name}")
    
    try:
        response = requests.get(url, timeout=10)
        if response.status_code != 200:
            print(f"  ❌ FAIL - HTTP {response.status_code}")
            failures.append({
                "test": name,
                "error": f"HTTP {response.status_code}"
            })
            return
        
        data = response.json()
        actual_name = data.get("name", "")
        
        # Check name field
        if actual_name == expected_name:
            print(f"  ✅ name field matches: '{actual_name}'")
            
            # If expected_codepoint is provided, verify it
            if expected_codepoint and len(actual_name) > 0:
                actual_codepoint = ord(actual_name[0])
                if actual_codepoint == expected_codepoint:
                    print(f"  ✅ codepoint matches: U+{actual_codepoint:04X}")
                    tests_passed += 1
                else:
                    print(f"  ❌ FAIL - Expected codepoint U+{expected_codepoint:04X}, got U+{actual_codepoint:04X}")
                    failures.append({
                        "test": name,
                        "field": "codepoint",
                        "expected": f"U+{expected_codepoint:04X}",
                        "actual": f"U+{actual_codepoint:04X}"
                    })
            else:
                tests_passed += 1
        else:
            print(f"  ❌ FAIL - Expected name='{expected_name}', got '{actual_name}'")
            failures.append({
                "test": name,
                "field": "name",
                "expected": expected_name,
                "actual": actual_name
            })
    
    except Exception as e:
        print(f"  ❌ FAIL - Error: {str(e)}")
        failures.append({
            "test": name,
            "error": str(e)
        })

# Test manifest.json
test_manifest(
    "manifest.json",
    f"{FRONTEND_URL}/manifest.json",
    "danya & rachel"
)

# Test manifest-as-rachel.json (should have ZWS)
test_manifest(
    "manifest-as-rachel.json",
    f"{FRONTEND_URL}/manifest-as-rachel.json",
    "\u200b",  # Zero-Width Space
    0x200B
)

# Test manifest-as-danya.json (should have ZWS)
test_manifest(
    "manifest-as-danya.json",
    f"{FRONTEND_URL}/manifest-as-danya.json",
    "\u200b",  # Zero-Width Space
    0x200B
)

# Print summary
print("\n" + "=" * 70)
print(f"📊 Test Summary: {tests_passed}/{tests_run} passed")
print("=" * 70)

if failures:
    print("\n❌ Failed Tests:")
    for i, failure in enumerate(failures, 1):
        print(f"\n{i}. {failure.get('test', 'Unknown')}")
        if 'error' in failure:
            print(f"   Error: {failure['error']}")
        elif 'field' in failure:
            print(f"   Field: {failure['field']}")
            print(f"   Expected: {failure.get('expected', 'N/A')}")
            print(f"   Actual: {failure.get('actual', 'N/A')}")

sys.exit(0 if tests_passed == tests_run else 1)
