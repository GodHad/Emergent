"""
Iteration 6 Push Notification Payload Contract Tests

Tests the new iOS PWA push notification banner contract where:
- title = sender name (e.g., 'rachel', 'danya', or 'new message')
- body = count phrase ('1 new message', 'N new messages', or 'notifications enabled')
- Per-identity manifests use ZWS (U+200B) for name/short_name
- Main manifest uses 'danya & rachel'
"""
import asyncio
import json
import sys
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
from unittest.mock import patch

# Add backend to path
sys.path.insert(0, str(Path(__file__).parent / "backend"))

from motor.motor_asyncio import AsyncIOMotorClient
from dotenv import load_dotenv
import os

# Load environment
load_dotenv(Path(__file__).parent / "backend" / ".env")
MONGO_URL = os.environ["MONGO_URL"]
DB_NAME = os.environ["DB_NAME"]

# Import backend server module
import server

# Global list to capture push payloads
captured_payloads: List[Dict[str, Any]] = []


def mock_send_one_push_sync(
    subscription: Dict[str, Any], payload: Dict[str, Any]
) -> Tuple[Optional[int], Optional[str]]:
    """Mock _send_one_push_sync to capture payloads instead of sending."""
    captured_payloads.append({
        "subscription": subscription,
        "payload": payload
    })
    print(f"  📦 Captured payload: {json.dumps(payload, indent=4)}")
    # Return success
    return None, None


class PushPayloadTester:
    def __init__(self):
        self.tests_run = 0
        self.tests_passed = 0
        self.failures = []
        self.client = None
        self.db = None
        self.push_subs_col = None

    async def setup(self):
        """Setup MongoDB connection"""
        self.client = AsyncIOMotorClient(MONGO_URL)
        self.db = self.client[DB_NAME]
        self.push_subs_col = self.db["push_subscriptions"]
        print("✅ MongoDB connection established")
        
        # Clean up ALL test subscriptions from previous runs (any device_id starting with "test-")
        result = await self.push_subs_col.delete_many({
            "device_id": {"$regex": "^test-"}
        })
        if result.deleted_count > 0:
            print(f"✅ Cleaned up {result.deleted_count} leftover test subscriptions from previous runs")

    async def teardown(self):
        """Cleanup test data and close connections"""
        if self.push_subs_col is not None:
            # Clean up test subscriptions
            await self.push_subs_col.delete_many({
                "device_id": {"$regex": "^test-iter6-"}
            })
        if self.client is not None:
            self.client.close()
        print("✅ Cleanup completed")

    async def create_test_subscription(self, device_id: str, name: str = "", unread_count: int = 0) -> Dict[str, Any]:
        """Create a test push subscription in MongoDB"""
        subscription = {
            "endpoint": f"https://fcm.googleapis.com/fcm/send/{device_id}",
            "keys": {
                "p256dh": "BNcRdreALRFXTkOOUHK1EtK2wtaz5Ry4YfYCA_0QTpQtUbVlUls0VJXg7A8u-Ts1XbjhazAkj7I99e8QcYP7DkM=",
                "auth": "tBHItJI5svbpez7KI4CCXg=="
            }
        }
        
        await self.push_subs_col.update_one(
            {"device_id": device_id},
            {
                "$set": {
                    "device_id": device_id,
                    "subscription": subscription,
                    "name": name,
                    "unread_count": unread_count,
                }
            },
            upsert=True
        )
        return subscription
    
    async def cleanup_all_test_devices(self):
        """Clean up ALL test devices between tests"""
        result = await self.push_subs_col.delete_many({
            "device_id": {"$regex": "^test-iter6-"}
        })
        return result.deleted_count

    def assert_payload_field(self, payload: Dict[str, Any], field: str, expected: Any, test_name: str):
        """Assert a payload field matches expected value"""
        actual = payload.get(field)
        if actual == expected:
            print(f"    ✅ {field}='{actual}' (expected: '{expected}')")
            return True
        else:
            print(f"    ❌ {field}='{actual}' (expected: '{expected}')")
            self.failures.append({
                "test": test_name,
                "field": field,
                "expected": expected,
                "actual": actual
            })
            return False

    def assert_payload_field_absent(self, payload: Dict[str, Any], field: str, test_name: str):
        """Assert a payload field is NOT present"""
        if field not in payload:
            print(f"    ✅ {field} is absent (as expected)")
            return True
        else:
            print(f"    ❌ {field}='{payload[field]}' (should be absent)")
            self.failures.append({
                "test": test_name,
                "field": field,
                "expected": "absent",
                "actual": payload[field]
            })
            return False

    async def test_push_test_endpoint_as_rachel(self):
        """Test POST /api/push/test/{device_id}?as_identity=rachel"""
        self.tests_run += 1
        test_name = "POST /api/push/test as_identity=rachel"
        print(f"\n🔍 Test {self.tests_run}: {test_name}")
        
        device_id = "test-iter6-device-1"
        await self.create_test_subscription(device_id, "Rachel")
        
        global captured_payloads
        captured_payloads = []
        
        # Call the push_test endpoint
        with patch.object(server, '_send_one_push_sync', side_effect=mock_send_one_push_sync):
            result = await server.push_test(device_id=device_id, as_identity="rachel")
        
        if not captured_payloads:
            print(f"  ❌ FAIL - No payload captured")
            self.failures.append({"test": test_name, "error": "No payload captured"})
            return
        
        payload = captured_payloads[0]["payload"]
        
        # Assert payload fields
        all_pass = True
        all_pass &= self.assert_payload_field(payload, "title", "danya", test_name)
        all_pass &= self.assert_payload_field(payload, "body", "notifications enabled", test_name)
        all_pass &= self.assert_payload_field(payload, "author_name", "danya", test_name)
        all_pass &= self.assert_payload_field(payload, "tag", "danya-rachel-test", test_name)
        all_pass &= self.assert_payload_field(payload, "badge_count", 0, test_name)
        all_pass &= self.assert_payload_field(payload, "force_show", True, test_name)
        
        if all_pass:
            self.tests_passed += 1
            print(f"  ✅ PASS")
        else:
            print(f"  ❌ FAIL")

    async def test_push_test_endpoint_as_danya(self):
        """Test POST /api/push/test/{device_id}?as_identity=danya"""
        self.tests_run += 1
        test_name = "POST /api/push/test as_identity=danya"
        print(f"\n🔍 Test {self.tests_run}: {test_name}")
        
        device_id = "test-iter6-device-2"
        await self.create_test_subscription(device_id, "Danya")
        
        global captured_payloads
        captured_payloads = []
        
        # Call the push_test endpoint
        with patch.object(server, '_send_one_push_sync', side_effect=mock_send_one_push_sync):
            result = await server.push_test(device_id=device_id, as_identity="danya")
        
        if not captured_payloads:
            print(f"  ❌ FAIL - No payload captured")
            self.failures.append({"test": test_name, "error": "No payload captured"})
            return
        
        payload = captured_payloads[0]["payload"]
        
        # Assert payload fields
        all_pass = True
        all_pass &= self.assert_payload_field(payload, "title", "rachel", test_name)
        all_pass &= self.assert_payload_field(payload, "body", "notifications enabled", test_name)
        all_pass &= self.assert_payload_field(payload, "author_name", "rachel", test_name)
        all_pass &= self.assert_payload_field(payload, "tag", "danya-rachel-test", test_name)
        all_pass &= self.assert_payload_field(payload, "badge_count", 0, test_name)
        all_pass &= self.assert_payload_field(payload, "force_show", True, test_name)
        
        if all_pass:
            self.tests_passed += 1
            print(f"  ✅ PASS")
        else:
            print(f"  ❌ FAIL")

    async def test_push_test_endpoint_no_identity(self):
        """Test POST /api/push/test/{device_id} (no as_identity)"""
        self.tests_run += 1
        test_name = "POST /api/push/test no as_identity"
        print(f"\n🔍 Test {self.tests_run}: {test_name}")
        
        device_id = "test-iter6-device-3"
        await self.create_test_subscription(device_id, "")
        
        global captured_payloads
        captured_payloads = []
        
        # Call the push_test endpoint
        with patch.object(server, '_send_one_push_sync', side_effect=mock_send_one_push_sync):
            result = await server.push_test(device_id=device_id, as_identity="")
        
        if not captured_payloads:
            print(f"  ❌ FAIL - No payload captured")
            self.failures.append({"test": test_name, "error": "No payload captured"})
            return
        
        payload = captured_payloads[0]["payload"]
        
        # Assert payload fields
        all_pass = True
        all_pass &= self.assert_payload_field(payload, "title", "new message", test_name)
        all_pass &= self.assert_payload_field(payload, "body", "notifications enabled", test_name)
        all_pass &= self.assert_payload_field(payload, "author_name", "new message", test_name)
        all_pass &= self.assert_payload_field(payload, "tag", "danya-rachel-test", test_name)
        all_pass &= self.assert_payload_field(payload, "badge_count", 0, test_name)
        all_pass &= self.assert_payload_field(payload, "force_show", True, test_name)
        
        if all_pass:
            self.tests_passed += 1
            print(f"  ✅ PASS")
        else:
            print(f"  ❌ FAIL")

    async def test_push_test_endpoint_no_subscription(self):
        """Test POST /api/push/test/{device_id} (no subscription)"""
        self.tests_run += 1
        test_name = "POST /api/push/test no subscription"
        print(f"\n🔍 Test {self.tests_run}: {test_name}")
        
        device_id = "test-iter6-nonexistent"
        
        # Call the push_test endpoint (should return error)
        result = await server.push_test(device_id=device_id, as_identity="rachel")
        
        if result.get("ok") is False and "no subscription" in result.get("error", "").lower():
            print(f"  ✅ PASS - Correctly returned error: {result.get('error')}")
            self.tests_passed += 1
        else:
            print(f"  ❌ FAIL - Expected error about no subscription, got: {result}")
            self.failures.append({
                "test": test_name,
                "expected": "error: no subscription",
                "actual": result
            })

    async def test_post_with_author_name_rachel(self):
        """Test POST /api/posts with author_name='rachel' triggers correct push"""
        self.tests_run += 1
        test_name = "POST /api/posts author_name=rachel"
        print(f"\n🔍 Test {self.tests_run}: {test_name}")
        
        # Clean up ALL test devices first
        await self.cleanup_all_test_devices()
        
        # Create two devices: sender (rachel) and receiver (danya)
        sender_device = "test-iter6-sender-rachel"
        receiver_device = "test-iter6-receiver-danya"
        
        await self.create_test_subscription(sender_device, "Rachel", unread_count=0)
        await self.create_test_subscription(receiver_device, "Danya", unread_count=0)
        
        global captured_payloads
        captured_payloads = []
        
        # Create a post from rachel
        post = server.Post(
            device_id=sender_device,
            type="text",
            text="Hello from Rachel!",
            author_name="rachel"
        )
        
        # Call send_push_to_others with monkeypatch
        with patch.object(server, '_send_one_push_sync', side_effect=mock_send_one_push_sync):
            await server.send_push_to_others(post)
        
        if not captured_payloads:
            print(f"  ❌ FAIL - No payload captured")
            self.failures.append({"test": test_name, "error": "No payload captured"})
            return
        
        payload = captured_payloads[0]["payload"]
        
        # Assert payload fields
        all_pass = True
        all_pass &= self.assert_payload_field(payload, "title", "rachel", test_name)
        all_pass &= self.assert_payload_field(payload, "body", "1 new message", test_name)
        all_pass &= self.assert_payload_field(payload, "author_name", "rachel", test_name)
        all_pass &= self.assert_payload_field(payload, "tag", "danya-rachel-post", test_name)
        all_pass &= self.assert_payload_field(payload, "badge_count", 1, test_name)
        # CRITICALLY: force_show should NOT be present for real posts
        all_pass &= self.assert_payload_field_absent(payload, "force_show", test_name)
        
        if all_pass:
            self.tests_passed += 1
            print(f"  ✅ PASS")
        else:
            print(f"  ❌ FAIL")

    async def test_post_with_author_name_danya(self):
        """Test POST /api/posts with author_name='danya' triggers correct push"""
        self.tests_run += 1
        test_name = "POST /api/posts author_name=danya"
        print(f"\n🔍 Test {self.tests_run}: {test_name}")
        
        # Clean up ALL test devices first
        await self.cleanup_all_test_devices()
        
        # Create two devices: sender (danya) and receiver (rachel)
        sender_device = "test-iter6-sender-danya"
        receiver_device = "test-iter6-receiver-rachel"
        
        await self.create_test_subscription(sender_device, "Danya", unread_count=0)
        await self.create_test_subscription(receiver_device, "Rachel", unread_count=0)
        
        global captured_payloads
        captured_payloads = []
        
        # Create a post from danya
        post = server.Post(
            device_id=sender_device,
            type="text",
            text="Hello from Danya!",
            author_name="danya"
        )
        
        # Call send_push_to_others with monkeypatch
        with patch.object(server, '_send_one_push_sync', side_effect=mock_send_one_push_sync):
            await server.send_push_to_others(post)
        
        if not captured_payloads:
            print(f"  ❌ FAIL - No payload captured")
            self.failures.append({"test": test_name, "error": "No payload captured"})
            return
        
        payload = captured_payloads[0]["payload"]
        
        # Assert payload fields
        all_pass = True
        all_pass &= self.assert_payload_field(payload, "title", "danya", test_name)
        all_pass &= self.assert_payload_field(payload, "body", "1 new message", test_name)
        all_pass &= self.assert_payload_field(payload, "author_name", "danya", test_name)
        all_pass &= self.assert_payload_field(payload, "tag", "danya-rachel-post", test_name)
        all_pass &= self.assert_payload_field(payload, "badge_count", 1, test_name)
        # CRITICALLY: force_show should NOT be present for real posts
        all_pass &= self.assert_payload_field_absent(payload, "force_show", test_name)
        
        if all_pass:
            self.tests_passed += 1
            print(f"  ✅ PASS")
        else:
            print(f"  ❌ FAIL")

    async def test_post_with_empty_author_name(self):
        """Test POST /api/posts with empty author_name triggers correct push"""
        self.tests_run += 1
        test_name = "POST /api/posts empty author_name"
        print(f"\n🔍 Test {self.tests_run}: {test_name}")
        
        # Clean up ALL test devices first
        await self.cleanup_all_test_devices()
        
        # Create two devices
        sender_device = "test-iter6-sender-anon"
        receiver_device = "test-iter6-receiver-anon"
        
        await self.create_test_subscription(sender_device, "", unread_count=0)
        await self.create_test_subscription(receiver_device, "", unread_count=0)
        
        global captured_payloads
        captured_payloads = []
        
        # Create a post with empty author_name
        post = server.Post(
            device_id=sender_device,
            type="text",
            text="Hello from anonymous!",
            author_name=""
        )
        
        # Call send_push_to_others with monkeypatch
        with patch.object(server, '_send_one_push_sync', side_effect=mock_send_one_push_sync):
            await server.send_push_to_others(post)
        
        if not captured_payloads:
            print(f"  ❌ FAIL - No payload captured")
            self.failures.append({"test": test_name, "error": "No payload captured"})
            return
        
        payload = captured_payloads[0]["payload"]
        
        # Assert payload fields - title should be "new message" (NOT the heart emoji)
        all_pass = True
        all_pass &= self.assert_payload_field(payload, "title", "new message", test_name)
        all_pass &= self.assert_payload_field(payload, "body", "1 new message", test_name)
        all_pass &= self.assert_payload_field(payload, "author_name", "new message", test_name)
        all_pass &= self.assert_payload_field(payload, "tag", "danya-rachel-post", test_name)
        all_pass &= self.assert_payload_field(payload, "badge_count", 1, test_name)
        # CRITICALLY: force_show should NOT be present for real posts
        all_pass &= self.assert_payload_field_absent(payload, "force_show", test_name)
        
        if all_pass:
            self.tests_passed += 1
            print(f"  ✅ PASS")
        else:
            print(f"  ❌ FAIL")

    async def test_post_multiple_messages_count(self):
        """Test POST /api/posts with multiple messages shows 'N new messages'"""
        self.tests_run += 1
        test_name = "POST /api/posts multiple messages count"
        print(f"\n🔍 Test {self.tests_run}: {test_name}")
        
        # Clean up ALL test devices first
        await self.cleanup_all_test_devices()
        
        # Create two devices
        sender_device = "test-iter6-sender-multi"
        receiver_device = "test-iter6-receiver-multi"
        
        await self.create_test_subscription(sender_device, "Rachel", unread_count=0)
        # Set unread count to 2 for receiver (simulating 2 previous unread messages)
        await self.create_test_subscription(receiver_device, "Danya", unread_count=2)
        
        global captured_payloads
        captured_payloads = []
        
        # Create a post (this will be the 3rd unread message)
        post = server.Post(
            device_id=sender_device,
            type="text",
            text="Third message!",
            author_name="rachel"
        )
        
        # Call send_push_to_others with monkeypatch
        with patch.object(server, '_send_one_push_sync', side_effect=mock_send_one_push_sync):
            await server.send_push_to_others(post)
        
        if not captured_payloads:
            print(f"  ❌ FAIL - No payload captured")
            self.failures.append({"test": test_name, "error": "No payload captured"})
            return
        
        payload = captured_payloads[0]["payload"]
        
        # Assert payload fields - body should be "3 new messages"
        all_pass = True
        all_pass &= self.assert_payload_field(payload, "title", "rachel", test_name)
        all_pass &= self.assert_payload_field(payload, "body", "3 new messages", test_name)
        all_pass &= self.assert_payload_field(payload, "badge_count", 3, test_name)
        
        if all_pass:
            self.tests_passed += 1
            print(f"  ✅ PASS")
        else:
            print(f"  ❌ FAIL")

    def summary(self):
        """Print test summary"""
        print("\n" + "=" * 70)
        print(f"📊 Test Summary: {self.tests_passed}/{self.tests_run} passed")
        print("=" * 70)
        
        if self.failures:
            print("\n❌ Failed Tests:")
            for i, failure in enumerate(self.failures, 1):
                print(f"\n{i}. {failure.get('test', 'Unknown')}")
                if 'error' in failure:
                    print(f"   Error: {failure['error']}")
                elif 'field' in failure:
                    print(f"   Field: {failure['field']}")
                    print(f"   Expected: {failure.get('expected', 'N/A')}")
                    print(f"   Actual: {failure.get('actual', 'N/A')}")
                else:
                    print(f"   Details: {failure}")
        
        return self.tests_passed == self.tests_run


async def main():
    print("=" * 70)
    print("ITERATION 6 PUSH NOTIFICATION PAYLOAD CONTRACT TESTS")
    print("=" * 70)
    
    tester = PushPayloadTester()
    
    try:
        await tester.setup()
        
        # Run all tests
        await tester.test_push_test_endpoint_as_rachel()
        await tester.test_push_test_endpoint_as_danya()
        await tester.test_push_test_endpoint_no_identity()
        await tester.test_push_test_endpoint_no_subscription()
        await tester.test_post_with_author_name_rachel()
        await tester.test_post_with_author_name_danya()
        await tester.test_post_with_empty_author_name()
        await tester.test_post_multiple_messages_count()
        
        # Print summary
        all_passed = tester.summary()
        
        return 0 if all_passed else 1
        
    finally:
        await tester.teardown()


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)
