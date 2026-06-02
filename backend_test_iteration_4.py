"""
Backend Payload Verification Test for Iteration 4

Tests the exact push notification payload structure for:
1. Test endpoint body changed to 'notifications enabled' (not '1 new message')
2. Test endpoint includes force_show=True
3. Real post payloads DO NOT include force_show (or include force_show=False)

This test monkeypatches _send_one_push_sync to capture the exact payload dict
that pywebpush receives, then asserts each field.
"""
import asyncio
import json
import os
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
from unittest.mock import patch

# Add backend to path so we can import server
sys.path.insert(0, str(Path(__file__).parent / "backend"))

from dotenv import load_dotenv

# Load backend .env
load_dotenv(Path(__file__).parent / "backend" / ".env")

# Import after env is loaded
import server
from motor.motor_asyncio import AsyncIOMotorClient

# Backend URL from frontend .env
load_dotenv(Path(__file__).parent / "frontend" / ".env")
BACKEND_URL = os.environ.get("REACT_APP_BACKEND_URL", "http://localhost:8001")
API_BASE = f"{BACKEND_URL}/api"

print(f"Testing backend at: {API_BASE}\n")


class PayloadCapture:
    """Captures push payloads sent via _send_one_push_sync"""
    
    def __init__(self):
        self.payloads: List[Dict[str, Any]] = []
        self.subscriptions: List[Dict[str, Any]] = []
        self.original_send = None
    
    def mock_send(self, subscription: Dict[str, Any], payload: Dict[str, Any]) -> Tuple[Optional[int], Optional[str]]:
        """Mock _send_one_push_sync to capture payloads"""
        self.subscriptions.append(subscription)
        self.payloads.append(payload)
        # Return success (None, None)
        return None, None
    
    def clear(self):
        """Clear captured payloads"""
        self.payloads.clear()
        self.subscriptions.clear()
    
    def get_last_payload(self) -> Optional[Dict[str, Any]]:
        """Get the most recent captured payload"""
        return self.payloads[-1] if self.payloads else None
    
    def get_all_payloads(self) -> List[Dict[str, Any]]:
        """Get all captured payloads"""
        return self.payloads.copy()


class TestRunner:
    def __init__(self):
        self.tests_run = 0
        self.tests_passed = 0
        self.failures = []
        self.capture = PayloadCapture()
        self.db_client = None
        self.db = None
        self.push_subs_col = None
    
    async def setup(self):
        """Setup test database connection"""
        mongo_url = os.environ.get("MONGO_URL", "mongodb://localhost:27017")
        db_name = os.environ.get("DB_NAME", "test_database")
        self.db_client = AsyncIOMotorClient(mongo_url)
        self.db = self.db_client[db_name]
        self.push_subs_col = self.db["push_subscriptions"]
        print(f"✓ Connected to MongoDB: {mongo_url}/{db_name}\n")
    
    async def teardown(self):
        """Cleanup test data and close connections"""
        if self.push_subs_col is not None:
            # Clean up test subscriptions
            await self.push_subs_col.delete_many({
                "device_id": {"$regex": "^test-iter4-"}
            })
        if self.db_client:
            self.db_client.close()
        print("\n✓ Cleaned up test data and closed connections")
    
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


async def main():
    runner = TestRunner()
    await runner.setup()
    
    print("=" * 70)
    print("ITERATION 4: PUSH PAYLOAD VERIFICATION TESTS")
    print("=" * 70 + "\n")
    
    # Monkeypatch _send_one_push_sync to capture payloads
    with patch.object(server, '_send_one_push_sync', runner.capture.mock_send):
        
        # ====================================================================
        # TEST 1: POST /api/push/test/{device_id}?as_identity=rachel
        # Expected payload: title='danya', body='notifications enabled',
        #                   force_show=True, badge_count=0
        # ====================================================================
        print("\n" + "-" * 70)
        print("TEST GROUP 1: Test Endpoint with as_identity=rachel")
        print("-" * 70 + "\n")
        
        # Insert fake subscription for test-iter4-device-1
        device_1_id = "test-iter4-device-1"
        fake_sub_1 = {
            "device_id": device_1_id,
            "subscription": {
                "endpoint": "https://fcm.googleapis.com/fcm/send/test-iter4-1",
                "keys": {
                    "p256dh": "BNcRdreALRFXTkOOUHK1EtK2wtaz5Ry4YfYCA_0QTpQtUbVlUls0VJXg7A8u-Ts1XbjhazAkj7I99e8QcYP7DkM=",
                    "auth": "tBHItJI5svbpez7KI4CCXg=="
                }
            },
            "name": "test-device-1",
            "unread_count": 0
        }
        await runner.push_subs_col.insert_one(fake_sub_1)
        print(f"✓ Inserted test subscription for {device_1_id}")
        
        # Clear captured payloads
        runner.capture.clear()
        
        # Call the test endpoint
        import requests
        resp = requests.post(f"{API_BASE}/push/test/{device_1_id}?as_identity=rachel", timeout=10)
        print(f"✓ POST /api/push/test/{device_1_id}?as_identity=rachel - Status: {resp.status_code}")
        
        # Wait for async background task
        await asyncio.sleep(0.5)
        
        # Get captured payload
        payload_1 = runner.capture.get_last_payload()
        print(f"✓ Captured payload: {json.dumps(payload_1, indent=2)}")
        
        # Verify payload structure
        runner.test(
            "Payload has title='danya' (opposite of as_identity=rachel)",
            lambda: (
                payload_1 is not None and
                payload_1.get('title') == 'danya'
            ) or (_ for _ in ()).throw(AssertionError(f"Expected title='danya', got {payload_1.get('title') if payload_1 else 'None'}"))
        )
        
        runner.test(
            "Payload has body='notifications enabled' (NOT '1 new message')",
            lambda: (
                payload_1 is not None and
                payload_1.get('body') == 'notifications enabled'
            ) or (_ for _ in ()).throw(AssertionError(f"Expected body='notifications enabled', got {payload_1.get('body') if payload_1 else 'None'}"))
        )
        
        runner.test(
            "Payload has force_show=True",
            lambda: (
                payload_1 is not None and
                payload_1.get('force_show') is True
            ) or (_ for _ in ()).throw(AssertionError(f"Expected force_show=True, got {payload_1.get('force_show') if payload_1 else 'None'}"))
        )
        
        runner.test(
            "Payload has badge_count=0",
            lambda: (
                payload_1 is not None and
                payload_1.get('badge_count') == 0
            ) or (_ for _ in ()).throw(AssertionError(f"Expected badge_count=0, got {payload_1.get('badge_count') if payload_1 else 'None'}"))
        )
        
        runner.test(
            "Payload has tag='danya-rachel-test'",
            lambda: (
                payload_1 is not None and
                payload_1.get('tag') == 'danya-rachel-test'
            ) or (_ for _ in ()).throw(AssertionError(f"Expected tag='danya-rachel-test', got {payload_1.get('tag') if payload_1 else 'None'}"))
        )
        
        runner.test(
            "Payload has url='/'",
            lambda: (
                payload_1 is not None and
                payload_1.get('url') == '/'
            ) or (_ for _ in ()).throw(AssertionError(f"Expected url='/', got {payload_1.get('url') if payload_1 else 'None'}"))
        )
        
        # ====================================================================
        # TEST 2: POST /api/push/test/{device_id}?as_identity=danya
        # Expected payload: title='rachel', body='notifications enabled',
        #                   force_show=True
        # ====================================================================
        print("\n" + "-" * 70)
        print("TEST GROUP 2: Test Endpoint with as_identity=danya")
        print("-" * 70 + "\n")
        
        runner.capture.clear()
        
        resp = requests.post(f"{API_BASE}/push/test/{device_1_id}?as_identity=danya", timeout=10)
        print(f"✓ POST /api/push/test/{device_1_id}?as_identity=danya - Status: {resp.status_code}")
        
        await asyncio.sleep(0.5)
        
        payload_2 = runner.capture.get_last_payload()
        print(f"✓ Captured payload: {json.dumps(payload_2, indent=2)}")
        
        runner.test(
            "Payload has title='rachel' (opposite of as_identity=danya)",
            lambda: (
                payload_2 is not None and
                payload_2.get('title') == 'rachel'
            ) or (_ for _ in ()).throw(AssertionError(f"Expected title='rachel', got {payload_2.get('title') if payload_2 else 'None'}"))
        )
        
        runner.test(
            "Payload has body='notifications enabled'",
            lambda: (
                payload_2 is not None and
                payload_2.get('body') == 'notifications enabled'
            ) or (_ for _ in ()).throw(AssertionError(f"Expected body='notifications enabled', got {payload_2.get('body') if payload_2 else 'None'}"))
        )
        
        runner.test(
            "Payload has force_show=True",
            lambda: (
                payload_2 is not None and
                payload_2.get('force_show') is True
            ) or (_ for _ in ()).throw(AssertionError(f"Expected force_show=True, got {payload_2.get('force_show') if payload_2 else 'None'}"))
        )
        
        # ====================================================================
        # TEST 3: POST /api/push/test/{device_id} (no as_identity)
        # Expected payload: title='new message', body='notifications enabled',
        #                   force_show=True
        # ====================================================================
        print("\n" + "-" * 70)
        print("TEST GROUP 3: Test Endpoint without as_identity")
        print("-" * 70 + "\n")
        
        runner.capture.clear()
        
        resp = requests.post(f"{API_BASE}/push/test/{device_1_id}", timeout=10)
        print(f"✓ POST /api/push/test/{device_1_id} (no as_identity) - Status: {resp.status_code}")
        
        await asyncio.sleep(0.5)
        
        payload_3 = runner.capture.get_last_payload()
        print(f"✓ Captured payload: {json.dumps(payload_3, indent=2)}")
        
        runner.test(
            "Payload has title='new message' (fallback when no as_identity)",
            lambda: (
                payload_3 is not None and
                payload_3.get('title') == 'new message'
            ) or (_ for _ in ()).throw(AssertionError(f"Expected title='new message', got {payload_3.get('title') if payload_3 else 'None'}"))
        )
        
        runner.test(
            "Payload has body='notifications enabled'",
            lambda: (
                payload_3 is not None and
                payload_3.get('body') == 'notifications enabled'
            ) or (_ for _ in ()).throw(AssertionError(f"Expected body='notifications enabled', got {payload_3.get('body') if payload_3 else 'None'}"))
        )
        
        runner.test(
            "Payload has force_show=True",
            lambda: (
                payload_3 is not None and
                payload_3.get('force_show') is True
            ) or (_ for _ in ()).throw(AssertionError(f"Expected force_show=True, got {payload_3.get('force_show') if payload_3 else 'None'}"))
        )
        
        # ====================================================================
        # TEST 4: POST /api/push/test/{device_id} (no subscription)
        # Expected: {ok:false, error:'no subscription for this device'}
        # ====================================================================
        print("\n" + "-" * 70)
        print("TEST GROUP 4: Test Endpoint with no subscription")
        print("-" * 70 + "\n")
        
        runner.capture.clear()
        
        no_sub_device = "test-iter4-no-subscription"
        resp = requests.post(f"{API_BASE}/push/test/{no_sub_device}", timeout=10)
        print(f"✓ POST /api/push/test/{no_sub_device} (no subscription) - Status: {resp.status_code}")
        
        resp_data = resp.json()
        print(f"✓ Response: {json.dumps(resp_data, indent=2)}")
        
        runner.test(
            "Response has ok=false",
            lambda: resp_data.get('ok') is False or (_ for _ in ()).throw(AssertionError(f"Expected ok=false, got {resp_data.get('ok')}"))
        )
        
        runner.test(
            "Response has error='no subscription for this device'",
            lambda: (
                'no subscription for this device' in resp_data.get('error', '')
            ) or (_ for _ in ()).throw(AssertionError(f"Expected error containing 'no subscription for this device', got {resp_data.get('error')}"))
        )
        
        runner.test(
            "No push payload was sent (capture is empty)",
            lambda: len(runner.capture.get_all_payloads()) == 0 or (_ for _ in ()).throw(AssertionError(f"Expected no payloads, but captured {len(runner.capture.get_all_payloads())}"))
        )
        
        # ====================================================================
        # TEST 5: POST /api/posts with author_name='rachel'
        # Expected payload: title='rachel', body='1 new message',
        #                   tag='danya-rachel-post', NO force_show
        # ====================================================================
        print("\n" + "-" * 70)
        print("TEST GROUP 5: Real Post with author_name='rachel'")
        print("-" * 70 + "\n")
        
        # Insert a second subscription to receive the push
        device_2_id = "test-iter4-device-2"
        fake_sub_2 = {
            "device_id": device_2_id,
            "subscription": {
                "endpoint": "https://fcm.googleapis.com/fcm/send/test-iter4-2",
                "keys": {
                    "p256dh": "BNcRdreALRFXTkOOUHK1EtK2wtaz5Ry4YfYCA_0QTpQtUbVlUls0VJXg7A8u-Ts1XbjhazAkj7I99e8QcYP7DkM=",
                    "auth": "tBHItJI5svbpez7KI4CCXg=="
                }
            },
            "name": "test-device-2",
            "unread_count": 0
        }
        await runner.push_subs_col.insert_one(fake_sub_2)
        print(f"✓ Inserted test subscription for {device_2_id}")
        
        runner.capture.clear()
        
        # Create a post from device_1_id with author_name='rachel'
        resp = requests.post(
            f"{API_BASE}/posts",
            json={
                "device_id": device_1_id,
                "text": "Test post from rachel",
                "media": [],
                "audio": None,
                "author_name": "rachel"
            },
            timeout=10
        )
        print(f"✓ POST /api/posts with author_name='rachel' - Status: {resp.status_code}")
        
        # Wait for background task to send push
        await asyncio.sleep(2)
        
        payload_5 = runner.capture.get_last_payload()
        print(f"✓ Captured payload: {json.dumps(payload_5, indent=2)}")
        
        runner.test(
            "Payload has title='rachel' (from author_name)",
            lambda: (
                payload_5 is not None and
                payload_5.get('title') == 'rachel'
            ) or (_ for _ in ()).throw(AssertionError(f"Expected title='rachel', got {payload_5.get('title') if payload_5 else 'None'}"))
        )
        
        runner.test(
            "Payload has body='1 new message' (NOT 'notifications enabled')",
            lambda: (
                payload_5 is not None and
                payload_5.get('body') == '1 new message'
            ) or (_ for _ in ()).throw(AssertionError(f"Expected body='1 new message', got {payload_5.get('body') if payload_5 else 'None'}"))
        )
        
        runner.test(
            "Payload has tag='danya-rachel-post'",
            lambda: (
                payload_5 is not None and
                payload_5.get('tag') == 'danya-rachel-post'
            ) or (_ for _ in ()).throw(AssertionError(f"Expected tag='danya-rachel-post', got {payload_5.get('tag') if payload_5 else 'None'}"))
        )
        
        runner.test(
            "Payload DOES NOT have force_show (or force_show is absent/False)",
            lambda: (
                payload_5 is not None and
                ('force_show' not in payload_5 or payload_5.get('force_show') is False)
            ) or (_ for _ in ()).throw(AssertionError(f"Expected force_show to be absent or False, got {payload_5.get('force_show') if payload_5 else 'None'}"))
        )
        
        # ====================================================================
        # TEST 6: POST /api/posts with empty author_name
        # Expected payload: title='new message' (NOT '🖤'), NO force_show
        # ====================================================================
        print("\n" + "-" * 70)
        print("TEST GROUP 6: Real Post with empty author_name")
        print("-" * 70 + "\n")
        
        runner.capture.clear()
        
        # Create a post from device_2_id with empty author_name
        resp = requests.post(
            f"{API_BASE}/posts",
            json={
                "device_id": device_2_id,
                "text": "Test post with no author name",
                "media": [],
                "audio": None,
                "author_name": ""
            },
            timeout=10
        )
        print(f"✓ POST /api/posts with author_name='' - Status: {resp.status_code}")
        
        # Wait for background task to send push
        await asyncio.sleep(2)
        
        payload_6 = runner.capture.get_last_payload()
        print(f"✓ Captured payload: {json.dumps(payload_6, indent=2)}")
        
        runner.test(
            "Payload has title='new message' (NOT '🖤')",
            lambda: (
                payload_6 is not None and
                payload_6.get('title') == 'new message'
            ) or (_ for _ in ()).throw(AssertionError(f"Expected title='new message', got {payload_6.get('title') if payload_6 else 'None'}"))
        )
        
        runner.test(
            "Payload title does NOT contain '🖤' emoji",
            lambda: (
                payload_6 is not None and
                '🖤' not in payload_6.get('title', '')
            ) or (_ for _ in ()).throw(AssertionError(f"Expected title to NOT contain '🖤', got {payload_6.get('title') if payload_6 else 'None'}"))
        )
        
        runner.test(
            "Payload DOES NOT have force_show (or force_show is absent/False)",
            lambda: (
                payload_6 is not None and
                ('force_show' not in payload_6 or payload_6.get('force_show') is False)
            ) or (_ for _ in ()).throw(AssertionError(f"Expected force_show to be absent or False, got {payload_6.get('force_show') if payload_6 else 'None'}"))
        )
        
        # ====================================================================
        # TEST 7: No regression on other endpoints
        # ====================================================================
        print("\n" + "-" * 70)
        print("TEST GROUP 7: Regression Tests")
        print("-" * 70 + "\n")
        
        # Test VAPID public key endpoint
        resp = requests.get(f"{API_BASE}/push/vapid-public-key", timeout=10)
        print(f"✓ GET /api/push/vapid-public-key - Status: {resp.status_code}")
        vapid_data = resp.json()
        
        runner.test(
            "GET /api/push/vapid-public-key returns 200",
            lambda: resp.status_code == 200 or (_ for _ in ()).throw(AssertionError(f"Expected 200, got {resp.status_code}"))
        )
        
        runner.test(
            "VAPID key is not empty",
            lambda: bool(vapid_data.get('key')) or (_ for _ in ()).throw(AssertionError(f"VAPID key is empty"))
        )
        
        # Test GET /api/posts
        resp = requests.get(f"{API_BASE}/posts", timeout=10)
        print(f"✓ GET /api/posts - Status: {resp.status_code}")
        
        runner.test(
            "GET /api/posts returns 200",
            lambda: resp.status_code == 200 or (_ for _ in ()).throw(AssertionError(f"Expected 200, got {resp.status_code}"))
        )
        
        # Test POST /api/push/subscribe
        resp = requests.post(
            f"{API_BASE}/push/subscribe",
            json={
                "device_id": "test-iter4-regression",
                "subscription": {
                    "endpoint": "https://fcm.googleapis.com/fcm/send/test-iter4-regression",
                    "keys": {
                        "p256dh": "BNcRdreALRFXTkOOUHK1EtK2wtaz5Ry4YfYCA_0QTpQtUbVlUls0VJXg7A8u-Ts1XbjhazAkj7I99e8QcYP7DkM=",
                        "auth": "tBHItJI5svbpez7KI4CCXg=="
                    }
                },
                "name": "regression-test"
            },
            timeout=10
        )
        print(f"✓ POST /api/push/subscribe - Status: {resp.status_code}")
        
        runner.test(
            "POST /api/push/subscribe returns 200",
            lambda: resp.status_code == 200 or (_ for _ in ()).throw(AssertionError(f"Expected 200, got {resp.status_code}"))
        )
    
    # Cleanup
    await runner.teardown()
    
    # Print summary
    all_passed = runner.summary()
    
    return 0 if all_passed else 1


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)
