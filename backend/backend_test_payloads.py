"""
Direct payload verification tests for iteration 7.

This test file directly imports server.py and monkeypatches _send_one_push_sync
to capture the exact payloads being sent, verifying the iteration 7 contract:
  - title='my love' (always, regardless of author_name)
  - body='X new messages' or 'notifications enabled'
  - author_name='my love' (always)
  - force_show=True only for test pushes, NOT for real posts
"""
import asyncio
import sys
import uuid
from typing import Any, Dict, List, Optional, Tuple
from unittest.mock import AsyncMock, patch

import pytest

# Configure pytest-asyncio to use function scope
pytest_plugins = ('pytest_asyncio',)

# Import the server module to test directly
sys.path.insert(0, '/app/backend')
import server


class PayloadCapture:
    """Captures push payloads sent via _send_one_push_sync."""
    
    def __init__(self):
        self.payloads: List[Dict[str, Any]] = []
        self.subscriptions: List[Dict[str, Any]] = []
    
    def reset(self):
        self.payloads.clear()
        self.subscriptions.clear()
    
    def mock_send_one_push_sync(
        self, subscription: Dict[str, Any], payload: Dict[str, Any]
    ) -> Tuple[Optional[int], Optional[str]]:
        """Mock that captures payloads and returns success."""
        self.payloads.append(payload.copy())
        self.subscriptions.append(subscription.copy())
        return None, None  # Success


capture = PayloadCapture()


@pytest.fixture(autouse=True)
def reset_capture():
    """Reset capture state before each test."""
    capture.reset()
    yield


@pytest.fixture(autouse=True)
def patch_send_push():
    """Patch _send_one_push_sync to capture payloads."""
    with patch.object(server, '_send_one_push_sync', side_effect=capture.mock_send_one_push_sync):
        yield


@pytest.mark.asyncio
async def test_push_test_payload_structure():
    """Verify /api/push/test sends correct payload with force_show=True."""
    print("\n🔍 Testing push test payload structure...")
    
    device_id = f"test-{uuid.uuid4().hex[:8]}"
    
    # Create a subscription
    subscription = {
        "endpoint": f"https://fcm.googleapis.com/test-{device_id}",
        "keys": {"p256dh": "test-key", "auth": "test-auth"}
    }
    
    await server.push_subs_col.insert_one({
        "device_id": device_id,
        "subscription": subscription,
        "name": "test",
        "unread_count": 0
    })
    
    # Call push_test endpoint
    result = await server.push_test(device_id)
    
    # Verify result
    assert result.get("ok") is True, f"Expected ok=true, got {result}"
    
    # Verify payload was captured
    assert len(capture.payloads) == 1, f"Expected 1 payload, got {len(capture.payloads)}"
    
    payload = capture.payloads[0]
    print(f"Captured payload: {payload}")
    
    # Verify payload structure
    assert payload.get("title") == "my love", f"Expected title='my love', got {payload.get('title')}"
    assert payload.get("body") == "notifications enabled", f"Expected body='notifications enabled', got {payload.get('body')}"
    assert payload.get("author_name") == "my love", f"Expected author_name='my love', got {payload.get('author_name')}"
    assert payload.get("force_show") is True, f"Expected force_show=True, got {payload.get('force_show')}"
    assert payload.get("badge_count") == 0, f"Expected badge_count=0, got {payload.get('badge_count')}"
    assert payload.get("tag") == "danya-rachel-test", f"Expected tag='danya-rachel-test', got {payload.get('tag')}"
    
    print("✅ Push test payload structure is correct")
    
    # Cleanup
    await server.push_subs_col.delete_one({"device_id": device_id})


@pytest.mark.asyncio
async def test_post_push_payload_no_force_show():
    """Verify POST /api/posts sends push WITHOUT force_show."""
    print("\n🔍 Testing post push payload (no force_show)...")
    
    sender_id = f"sender-{uuid.uuid4().hex[:8]}"
    receiver_id = f"receiver-{uuid.uuid4().hex[:8]}"
    
    # Create receiver subscription
    subscription = {
        "endpoint": f"https://fcm.googleapis.com/test-{receiver_id}",
        "keys": {"p256dh": "test-key", "auth": "test-auth"}
    }
    
    await server.push_subs_col.insert_one({
        "device_id": receiver_id,
        "subscription": subscription,
        "name": "receiver",
        "unread_count": 0
    })
    
    # Create a post with author_name='rachel'
    post = server.Post(
        device_id=sender_id,
        text="Test message",
        author_name="rachel"
    )
    
    # Call send_push_to_others directly
    await server.send_push_to_others(post)
    
    # Wait a moment for async operations
    await asyncio.sleep(0.1)
    
    # Verify payload was captured
    assert len(capture.payloads) == 1, f"Expected 1 payload, got {len(capture.payloads)}"
    
    payload = capture.payloads[0]
    print(f"Captured payload: {payload}")
    
    # Verify payload structure
    assert payload.get("title") == "my love", f"Expected title='my love', got {payload.get('title')}"
    assert payload.get("body") == "1 new message", f"Expected body='1 new message', got {payload.get('body')}"
    assert payload.get("author_name") == "my love", f"Expected author_name='my love', got {payload.get('author_name')}"
    assert "force_show" not in payload, f"Expected NO force_show field, but found: {payload.get('force_show')}"
    assert payload.get("badge_count") == 1, f"Expected badge_count=1, got {payload.get('badge_count')}"
    assert payload.get("tag") == "danya-rachel-post", f"Expected tag='danya-rachel-post', got {payload.get('tag')}"
    
    print("✅ Post push payload is correct (no force_show)")
    
    # Cleanup
    await server.push_subs_col.delete_one({"device_id": receiver_id})
    await server.posts_col.delete_one({"id": post.id})


@pytest.mark.asyncio
async def test_post_push_multiple_messages():
    """Verify push body shows 'N new messages' for N>1."""
    print("\n🔍 Testing post push with multiple messages...")
    
    sender_id = f"sender-{uuid.uuid4().hex[:8]}"
    receiver_id = f"receiver-{uuid.uuid4().hex[:8]}"
    
    # Create receiver subscription with unread_count=2
    subscription = {
        "endpoint": f"https://fcm.googleapis.com/test-{receiver_id}",
        "keys": {"p256dh": "test-key", "auth": "test-auth"}
    }
    
    await server.push_subs_col.insert_one({
        "device_id": receiver_id,
        "subscription": subscription,
        "name": "receiver",
        "unread_count": 2  # Already has 2 unread
    })
    
    # Create a post
    post = server.Post(
        device_id=sender_id,
        text="Test message",
        author_name="danya"
    )
    
    # Call send_push_to_others
    await server.send_push_to_others(post)
    await asyncio.sleep(0.1)
    
    # Verify payload
    assert len(capture.payloads) == 1
    payload = capture.payloads[0]
    print(f"Captured payload: {payload}")
    
    # Should show "3 new messages" (2 + 1)
    assert payload.get("body") == "3 new messages", f"Expected '3 new messages', got {payload.get('body')}"
    assert payload.get("badge_count") == 3, f"Expected badge_count=3, got {payload.get('badge_count')}"
    
    print("✅ Multiple messages payload is correct")
    
    # Cleanup
    await server.push_subs_col.delete_one({"device_id": receiver_id})
    await server.posts_col.delete_one({"id": post.id})


@pytest.mark.asyncio
async def test_post_with_empty_author_name():
    """Verify post with empty author_name still uses title='my love'."""
    print("\n🔍 Testing post with empty author_name...")
    
    sender_id = f"sender-{uuid.uuid4().hex[:8]}"
    receiver_id = f"receiver-{uuid.uuid4().hex[:8]}"
    
    subscription = {
        "endpoint": f"https://fcm.googleapis.com/test-{receiver_id}",
        "keys": {"p256dh": "test-key", "auth": "test-auth"}
    }
    
    await server.push_subs_col.insert_one({
        "device_id": receiver_id,
        "subscription": subscription,
        "name": "receiver",
        "unread_count": 0
    })
    
    # Create post with empty author_name
    post = server.Post(
        device_id=sender_id,
        text="Test message",
        author_name=""
    )
    
    await server.send_push_to_others(post)
    await asyncio.sleep(0.1)
    
    assert len(capture.payloads) == 1
    payload = capture.payloads[0]
    print(f"Captured payload: {payload}")
    
    assert payload.get("title") == "my love", f"Expected title='my love', got {payload.get('title')}"
    assert payload.get("author_name") == "my love", f"Expected author_name='my love', got {payload.get('author_name')}"
    
    print("✅ Empty author_name correctly uses 'my love'")
    
    # Cleanup
    await server.push_subs_col.delete_one({"device_id": receiver_id})
    await server.posts_col.delete_one({"id": post.id})


@pytest.mark.asyncio
async def test_post_with_arbitrary_author_name():
    """Verify post with arbitrary author_name still uses title='my love'."""
    print("\n🔍 Testing post with arbitrary author_name...")
    
    sender_id = f"sender-{uuid.uuid4().hex[:8]}"
    receiver_id = f"receiver-{uuid.uuid4().hex[:8]}"
    
    subscription = {
        "endpoint": f"https://fcm.googleapis.com/test-{receiver_id}",
        "keys": {"p256dh": "test-key", "auth": "test-auth"}
    }
    
    await server.push_subs_col.insert_one({
        "device_id": receiver_id,
        "subscription": subscription,
        "name": "receiver",
        "unread_count": 0
    })
    
    # Create post with arbitrary author_name
    post = server.Post(
        device_id=sender_id,
        text="Test message",
        author_name="something arbitrary"
    )
    
    await server.send_push_to_others(post)
    await asyncio.sleep(0.1)
    
    assert len(capture.payloads) == 1
    payload = capture.payloads[0]
    print(f"Captured payload: {payload}")
    
    # Title should STILL be 'my love', NOT 'something arbitrary'
    assert payload.get("title") == "my love", f"Expected title='my love', got {payload.get('title')}"
    assert payload.get("author_name") == "my love", f"Expected author_name='my love', got {payload.get('author_name')}"
    
    print("✅ Arbitrary author_name correctly ignored, uses 'my love'")
    
    # Cleanup
    await server.push_subs_col.delete_one({"device_id": receiver_id})
    await server.posts_col.delete_one({"id": post.id})


def main():
    """Run all payload verification tests."""
    print("=" * 80)
    print("Payload Verification Tests - Iteration 7")
    print("=" * 80)
    
    exit_code = pytest.main([
        __file__,
        "-v",
        "-s",
        "--tb=short",
        "--color=yes",
        "-p", "no:warnings",
        "--asyncio-mode=auto"
    ])
    
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
