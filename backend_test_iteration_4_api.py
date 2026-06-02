"""
Backend API Test for Iteration 4 - Push Notification Payload Verification

Since the backend runs as a separate service, we test via API endpoints and code review.

Tests:
1. Test endpoint behavior (response structure, error handling)
2. Code review of payload structure in server.py
3. Behavioral verification (unread counts, etc.)

Key Changes in Iteration 4:
- Test endpoint body changed to 'notifications enabled' (not '1 new message')
- Test endpoint includes force_show=True
- Real post payloads DO NOT include force_show
"""
import json
import os
import re
import sys
import time
from pathlib import Path

import requests
from dotenv import load_dotenv

# Load frontend .env to get REACT_APP_BACKEND_URL
load_dotenv(Path(__file__).parent / "frontend" / ".env")
BACKEND_URL = os.environ.get("REACT_APP_BACKEND_URL", "http://localhost:8001")
API_BASE = f"{BACKEND_URL}/api"

print(f"Testing backend at: {API_BASE}\n")


class TestRunner:
    def __init__(self):
        self.tests_run = 0
        self.tests_passed = 0
        self.failures = []
    
    def test(self, name: str, assertion_fn):
        """Run a single test"""
        self.tests_run += 1
        print(f"🔍 Test {self.tests_run}: {name}")
        
        try:
            assertion_fn()
            self.tests_passed += 1
            print(f"   ✅ PASS")
            return True
        except AssertionError as e:
            print(f"   ❌ FAIL - {str(e)}")
            self.failures.append({
                "test": name,
                "error": str(e)
            })
            return False
        except Exception as e:
            print(f"   ❌ FAIL - Unexpected error: {str(e)}")
            self.failures.append({
                "test": name,
                "error": f"Unexpected error: {str(e)}"
            })
            return False
    
    def summary(self):
        """Print test summary"""
        print("\n" + "=" * 70)
        print(f"📊 Test Summary: {self.tests_passed}/{self.tests_run} passed")
        print("=" * 70)
        
        if self.failures:
            print("\n❌ Failed Tests:")
            for i, failure in enumerate(self.failures, 1):
                print(f"\n{i}. {failure.get('test', 'Unknown')}")
                print(f"   Error: {failure['error']}")
        
        return self.tests_passed == self.tests_run


def read_server_code():
    """Read server.py to verify payload structure"""
    server_path = Path(__file__).parent / "backend" / "server.py"
    return server_path.read_text()


def main():
    runner = TestRunner()
    
    print("=" * 70)
    print("ITERATION 4: PUSH NOTIFICATION PAYLOAD VERIFICATION")
    print("=" * 70 + "\n")
    
    # ========================================================================
    # PART 1: API ENDPOINT TESTS
    # ========================================================================
    print("\n" + "-" * 70)
    print("PART 1: API ENDPOINT BEHAVIOR TESTS")
    print("-" * 70 + "\n")
    
    # Test 1: POST /api/push/test/{device_id} with NO subscription
    print("Test Group 1: Test endpoint with no subscription")
    no_sub_device = "test-iter4-no-sub-" + str(int(time.time()))
    resp = requests.post(f"{API_BASE}/push/test/{no_sub_device}", timeout=10)
    print(f"  POST /api/push/test/{no_sub_device} - Status: {resp.status_code}")
    resp_data = resp.json()
    print(f"  Response: {json.dumps(resp_data, indent=2)}")
    
    runner.test(
        "POST /api/push/test (no subscription) returns ok=false",
        lambda: resp_data.get('ok') is False or (_ for _ in ()).throw(
            AssertionError(f"Expected ok=false, got {resp_data.get('ok')}")
        )
    )
    
    runner.test(
        "POST /api/push/test (no subscription) returns error='no subscription for this device'",
        lambda: 'no subscription for this device' in resp_data.get('error', '') or (_ for _ in ()).throw(
            AssertionError(f"Expected error containing 'no subscription for this device', got {resp_data.get('error')}")
        )
    )
    
    # Test 2: Subscribe a device and test the endpoint
    print("\nTest Group 2: Test endpoint with subscription")
    test_device = "test-iter4-device-" + str(int(time.time()))
    
    # Subscribe
    sub_resp = requests.post(
        f"{API_BASE}/push/subscribe",
        json={
            "device_id": test_device,
            "subscription": {
                "endpoint": f"https://fcm.googleapis.com/fcm/send/test-iter4-{int(time.time())}",
                "keys": {
                    "p256dh": "BNcRdreALRFXTkOOUHK1EtK2wtaz5Ry4YfYCA_0QTpQtUbVlUls0VJXg7A8u-Ts1XbjhazAkj7I99e8QcYP7DkM=",
                    "auth": "tBHItJI5svbpez7KI4CCXg=="
                }
            },
            "name": "test-device"
        },
        timeout=10
    )
    print(f"  POST /api/push/subscribe - Status: {sub_resp.status_code}")
    
    runner.test(
        "POST /api/push/subscribe returns 200",
        lambda: sub_resp.status_code == 200 or (_ for _ in ()).throw(
            AssertionError(f"Expected 200, got {sub_resp.status_code}")
        )
    )
    
    # Test with as_identity=rachel
    print("\n  Testing with as_identity=rachel:")
    resp = requests.post(f"{API_BASE}/push/test/{test_device}?as_identity=rachel", timeout=10)
    print(f"    POST /api/push/test/{test_device}?as_identity=rachel - Status: {resp.status_code}")
    resp_data = resp.json()
    print(f"    Response: {json.dumps(resp_data, indent=2)}")
    
    # Note: We can't verify the actual push payload sent, but we can verify the endpoint works
    runner.test(
        "POST /api/push/test?as_identity=rachel returns 200 or ok=true/false",
        lambda: resp.status_code == 200 or (_ for _ in ()).throw(
            AssertionError(f"Expected 200, got {resp.status_code}")
        )
    )
    
    # Test with as_identity=danya
    print("\n  Testing with as_identity=danya:")
    resp = requests.post(f"{API_BASE}/push/test/{test_device}?as_identity=danya", timeout=10)
    print(f"    POST /api/push/test/{test_device}?as_identity=danya - Status: {resp.status_code}")
    resp_data = resp.json()
    print(f"    Response: {json.dumps(resp_data, indent=2)}")
    
    runner.test(
        "POST /api/push/test?as_identity=danya returns 200",
        lambda: resp.status_code == 200 or (_ for _ in ()).throw(
            AssertionError(f"Expected 200, got {resp.status_code}")
        )
    )
    
    # Test without as_identity
    print("\n  Testing without as_identity:")
    resp = requests.post(f"{API_BASE}/push/test/{test_device}", timeout=10)
    print(f"    POST /api/push/test/{test_device} - Status: {resp.status_code}")
    resp_data = resp.json()
    print(f"    Response: {json.dumps(resp_data, indent=2)}")
    
    runner.test(
        "POST /api/push/test (no as_identity) returns 200",
        lambda: resp.status_code == 200 or (_ for _ in ()).throw(
            AssertionError(f"Expected 200, got {resp.status_code}")
        )
    )
    
    # Test 3: Regression tests
    print("\nTest Group 3: Regression tests")
    
    # GET /api/push/vapid-public-key
    resp = requests.get(f"{API_BASE}/push/vapid-public-key", timeout=10)
    print(f"  GET /api/push/vapid-public-key - Status: {resp.status_code}")
    vapid_data = resp.json()
    
    runner.test(
        "GET /api/push/vapid-public-key returns 200",
        lambda: resp.status_code == 200 or (_ for _ in ()).throw(
            AssertionError(f"Expected 200, got {resp.status_code}")
        )
    )
    
    runner.test(
        "VAPID key is not empty",
        lambda: bool(vapid_data.get('key')) or (_ for _ in ()).throw(
            AssertionError("VAPID key is empty")
        )
    )
    
    # GET /api/posts
    resp = requests.get(f"{API_BASE}/posts", timeout=10)
    print(f"  GET /api/posts - Status: {resp.status_code}")
    
    runner.test(
        "GET /api/posts returns 200",
        lambda: resp.status_code == 200 or (_ for _ in ()).throw(
            AssertionError(f"Expected 200, got {resp.status_code}")
        )
    )
    
    # ========================================================================
    # PART 2: CODE REVIEW - VERIFY PAYLOAD STRUCTURE
    # ========================================================================
    print("\n" + "-" * 70)
    print("PART 2: CODE REVIEW - PAYLOAD STRUCTURE VERIFICATION")
    print("-" * 70 + "\n")
    
    server_code = read_server_code()
    
    # Verify test endpoint payload structure (lines 758-824)
    print("Reviewing /api/push/test endpoint (lines 758-824):")
    
    # Extract the test endpoint function
    test_endpoint_match = re.search(
        r'@api\.post\("/push/test/\{device_id\}"\).*?async def push_test.*?(?=\n@|\napp\.|\Z)',
        server_code,
        re.DOTALL
    )
    
    if test_endpoint_match:
        test_endpoint_code = test_endpoint_match.group(0)
        print("  ✓ Found push_test endpoint")
        
        # Check for body='notifications enabled'
        runner.test(
            "Code review: Test endpoint body is 'notifications enabled'",
            lambda: '"body": "notifications enabled"' in test_endpoint_code or (_ for _ in ()).throw(
                AssertionError("Expected body='notifications enabled' in test endpoint payload")
            )
        )
        
        # Check for force_show=True
        runner.test(
            "Code review: Test endpoint includes force_show=True",
            lambda: '"force_show": True' in test_endpoint_code or (_ for _ in ()).throw(
                AssertionError("Expected force_show=True in test endpoint payload")
            )
        )
        
        # Check for badge_count=0
        runner.test(
            "Code review: Test endpoint includes badge_count=0",
            lambda: '"badge_count": 0' in test_endpoint_code or (_ for _ in ()).throw(
                AssertionError("Expected badge_count=0 in test endpoint payload")
            )
        )
        
        # Check for tag='danya-rachel-test'
        runner.test(
            "Code review: Test endpoint includes tag='danya-rachel-test'",
            lambda: '"tag": "danya-rachel-test"' in test_endpoint_code or (_ for _ in ()).throw(
                AssertionError("Expected tag='danya-rachel-test' in test endpoint payload")
            )
        )
        
        # Check title logic
        runner.test(
            "Code review: Test endpoint title logic (danya→rachel, rachel→danya, else→new message)",
            lambda: (
                'if identity_clean == "danya":' in test_endpoint_code and
                'title_line = "rachel"' in test_endpoint_code and
                'elif identity_clean == "rachel":' in test_endpoint_code and
                'title_line = "danya"' in test_endpoint_code and
                'title_line = "new message"' in test_endpoint_code
            ) or (_ for _ in ()).throw(
                AssertionError("Expected correct title logic in test endpoint")
            )
        )
    else:
        print("  ⚠️  Could not find push_test endpoint in server.py")
    
    # Verify send_push_to_others payload structure (lines 481-540)
    print("\nReviewing send_push_to_others function (lines 481-540):")
    
    send_push_match = re.search(
        r'async def send_push_to_others\(post: Post\).*?(?=\nasync def|\ndef |\n@|\napp\.|\Z)',
        server_code,
        re.DOTALL
    )
    
    if send_push_match:
        send_push_code = send_push_match.group(0)
        print("  ✓ Found send_push_to_others function")
        
        # Check that force_show is NOT in the payload
        runner.test(
            "Code review: send_push_to_others does NOT include force_show in payload",
            lambda: '"force_show"' not in send_push_code or (_ for _ in ()).throw(
                AssertionError("Expected NO force_show in send_push_to_others payload")
            )
        )
        
        # Check for title logic using author_name
        runner.test(
            "Code review: send_push_to_others uses post.author_name for title",
            lambda: 'post.author_name' in send_push_code or (_ for _ in ()).throw(
                AssertionError("Expected post.author_name to be used for title")
            )
        )
        
        # Check for fallback to 'new message' (NOT '🖤')
        # Note: The docstring may contain '🖤' but the actual payload code should use 'new message'
        runner.test(
            "Code review: send_push_to_others falls back to 'new message' (NOT '🖤')",
            lambda: (
                'or "new message"' in send_push_code or "'new message'" in send_push_code
            ) or (_ for _ in ()).throw(
                AssertionError("Expected fallback to 'new message' in payload construction")
            )
        )
        
        # Check for body='1 new message' or 'N new messages'
        runner.test(
            "Code review: send_push_to_others body is '1 new message' or 'N new messages'",
            lambda: (
                '"1 new message"' in send_push_code or '1 new message' in send_push_code
            ) and (
                'new messages' in send_push_code
            ) or (_ for _ in ()).throw(
                AssertionError("Expected body to be '1 new message' or 'N new messages'")
            )
        )
        
        # Check for tag='danya-rachel-post'
        runner.test(
            "Code review: send_push_to_others includes tag='danya-rachel-post'",
            lambda: '"tag": "danya-rachel-post"' in send_push_code or 'danya-rachel-post' in send_push_code or (_ for _ in ()).throw(
                AssertionError("Expected tag='danya-rachel-post' in send_push_to_others payload")
            )
        )
    else:
        print("  ⚠️  Could not find send_push_to_others function in server.py")
    
    # ========================================================================
    # PART 3: MANIFEST & INDEX.HTML VERIFICATION
    # ========================================================================
    print("\n" + "-" * 70)
    print("PART 3: MANIFEST & INDEX.HTML VERIFICATION")
    print("-" * 70 + "\n")
    
    # Check manifest.json
    manifest_path = Path(__file__).parent / "frontend" / "public" / "manifest.json"
    if manifest_path.exists():
        manifest_data = json.loads(manifest_path.read_text())
        print("Reviewing manifest.json:")
        
        runner.test(
            "manifest.json name is empty or zero-width space",
            lambda: manifest_data.get('name', '').strip() == '' or manifest_data.get('name') == '​' or (_ for _ in ()).throw(
                AssertionError(f"Expected empty or zero-width name, got '{manifest_data.get('name')}'")
            )
        )
        
        runner.test(
            "manifest.json short_name is empty or zero-width space",
            lambda: manifest_data.get('short_name', '').strip() == '' or manifest_data.get('short_name') == '​' or (_ for _ in ()).throw(
                AssertionError(f"Expected empty or zero-width short_name, got '{manifest_data.get('short_name')}'")
            )
        )
        
        runner.test(
            "manifest.json description is empty or zero-width space",
            lambda: manifest_data.get('description', '').strip() == '' or manifest_data.get('description') == '​' or (_ for _ in ()).throw(
                AssertionError(f"Expected empty or zero-width description, got '{manifest_data.get('description')}'")
            )
        )
    
    # Check index.html
    index_path = Path(__file__).parent / "frontend" / "public" / "index.html"
    if index_path.exists():
        index_html = index_path.read_text()
        print("\nReviewing index.html:")
        
        runner.test(
            "index.html <title> is empty or zero-width space",
            lambda: '<title>​</title>' in index_html or '<title></title>' in index_html or (_ for _ in ()).throw(
                AssertionError("Expected empty or zero-width <title>")
            )
        )
        
        runner.test(
            "index.html meta description is empty or zero-width space",
            lambda: 'content="​"' in index_html or 'content=""' in index_html or (_ for _ in ()).throw(
                AssertionError("Expected empty or zero-width meta description")
            )
        )
        
        runner.test(
            "index.html apple-mobile-web-app-title is empty or zero-width space",
            lambda: 'apple-mobile-web-app-title" content="​"' in index_html or (_ for _ in ()).throw(
                AssertionError("Expected zero-width apple-mobile-web-app-title")
            )
        )
    
    # Print summary
    all_passed = runner.summary()
    
    return 0 if all_passed else 1


if __name__ == "__main__":
    sys.exit(main())
