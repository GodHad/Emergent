"""
Direct Backend Test for Push Payload Structure - Iteration 5

This test imports the backend module directly and monkeypatches _send_one_push_sync
to capture the exact payload being sent, verifying the iteration 5 contract:
- Test push: title='notifications enabled', body='', author_name=opposite_identity, force_show=True
- Real post: title='N new messages', body='', author_name=sender_identity, NO force_show
"""
import asyncio
import json
import sys
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

# Add backend to path
sys.path.insert(0, str(Path(__file__).parent / "backend"))

import pytest
from fastapi.testclient import TestClient


# Global to capture push payloads
captured_payloads = []


def mock_send_one_push_sync(subscription, payload):
    """Mock that captures the payload instead of sending"""
    global captured_payloads
    captured_payloads.append({
        "subscription": subscription,
        "payload": payload
    })
    # Return success (None, None)
    return None, None


@pytest.fixture
def client():
    """Create a test client with mocked push sending"""
    global captured_payloads
    captured_payloads = []
    
    # Import server after setting up mocks
    with patch('backend.server._send_one_push_sync', side_effect=mock_send_one_push_sync):
        from backend.server import app
        with TestClient(app) as test_client:
            yield test_client


def test_push_test_endpoint_as_rachel(client):
    """Test push endpoint with as_identity=rachel sends correct payload"""
    global captured_payloads
    captured_payloads = []
    
    # Subscribe a device
    device_id = "test-payload-device-1"
    response = client.post("/api/push/subscribe", json={
        "device_id": device_id,
        "subscription": {
            "endpoint": "https://test.example.com/push",
            "keys": {"p256dh": "test", "auth": "test"}
        },
        "name": "Test"
    })
    assert response.status_code == 200
    
    # Send test push with as_identity=rachel
    response = client.post(f"/api/push/test/{device_id}?as_identity=rachel")
    assert response.status_code == 200
    
    # Verify payload was captured
    assert len(captured_payloads) == 1, f"Expected 1 payload, got {len(captured_payloads)}"
    
    payload = captured_payloads[0]["payload"]
    print(f"\n📦 Captured payload for as_identity=rachel:")
    print(json.dumps(payload, indent=2))
    
    # Verify iteration 5 contract
    assert payload["title"] == "notifications enabled", f"Expected title='notifications enabled', got '{payload.get('title')}'"
    assert payload["body"] == "", f"Expected body='', got '{payload.get('body')}'"
    assert payload["author_name"] == "danya", f"Expected author_name='danya' (opposite of rachel), got '{payload.get('author_name')}'"
    assert payload["force_show"] is True, f"Expected force_show=True, got {payload.get('force_show')}"
    assert payload["badge_count"] == 0, f"Expected badge_count=0, got {payload.get('badge_count')}"
    assert payload["tag"] == "danya-rachel-test", f"Expected tag='danya-rachel-test', got '{payload.get('tag')}'"
    
    print("✅ Test push payload for as_identity=rachel is CORRECT")


def test_push_test_endpoint_as_danya(client):
    """Test push endpoint with as_identity=danya sends correct payload"""
    global captured_payloads
    captured_payloads = []
    
    # Subscribe a device
    device_id = "test-payload-device-2"
    response = client.post("/api/push/subscribe", json={
        "device_id": device_id,
        "subscription": {
            "endpoint": "https://test.example.com/push",
            "keys": {"p256dh": "test", "auth": "test"}
        },
        "name": "Test"
    })
    assert response.status_code == 200
    
    # Send test push with as_identity=danya
    response = client.post(f"/api/push/test/{device_id}?as_identity=danya")
    assert response.status_code == 200
    
    # Verify payload was captured
    assert len(captured_payloads) == 1, f"Expected 1 payload, got {len(captured_payloads)}"
    
    payload = captured_payloads[0]["payload"]
    print(f"\n📦 Captured payload for as_identity=danya:")
    print(json.dumps(payload, indent=2))
    
    # Verify iteration 5 contract
    assert payload["title"] == "notifications enabled", f"Expected title='notifications enabled', got '{payload.get('title')}'"
    assert payload["body"] == "", f"Expected body='', got '{payload.get('body')}'"
    assert payload["author_name"] == "rachel", f"Expected author_name='rachel' (opposite of danya), got '{payload.get('author_name')}'"
    assert payload["force_show"] is True, f"Expected force_show=True, got {payload.get('force_show')}"
    assert payload["badge_count"] == 0, f"Expected badge_count=0, got {payload.get('badge_count')}"
    assert payload["tag"] == "danya-rachel-test", f"Expected tag='danya-rachel-test', got '{payload.get('tag')}'"
    
    print("✅ Test push payload for as_identity=danya is CORRECT")


def test_push_test_endpoint_no_identity(client):
    """Test push endpoint without as_identity sends correct payload"""
    global captured_payloads
    captured_payloads = []
    
    # Subscribe a device
    device_id = "test-payload-device-3"
    response = client.post("/api/push/subscribe", json={
        "device_id": device_id,
        "subscription": {
            "endpoint": "https://test.example.com/push",
            "keys": {"p256dh": "test", "auth": "test"}
        },
        "name": "Test"
    })
    assert response.status_code == 200
    
    # Send test push without as_identity
    response = client.post(f"/api/push/test/{device_id}")
    assert response.status_code == 200
    
    # Verify payload was captured
    assert len(captured_payloads) == 1, f"Expected 1 payload, got {len(captured_payloads)}"
    
    payload = captured_payloads[0]["payload"]
    print(f"\n📦 Captured payload for no as_identity:")
    print(json.dumps(payload, indent=2))
    
    # Verify iteration 5 contract
    assert payload["title"] == "notifications enabled", f"Expected title='notifications enabled', got '{payload.get('title')}'"
    assert payload["body"] == "", f"Expected body='', got '{payload.get('body')}'"
    assert payload["author_name"] == "new message", f"Expected author_name='new message', got '{payload.get('author_name')}'"
    assert payload["force_show"] is True, f"Expected force_show=True, got {payload.get('force_show')}"
    assert payload["badge_count"] == 0, f"Expected badge_count=0, got {payload.get('badge_count')}"
    assert payload["tag"] == "danya-rachel-test", f"Expected tag='danya-rachel-test', got '{payload.get('tag')}'"
    
    print("✅ Test push payload for no as_identity is CORRECT")


def test_real_post_push_with_author_name(client):
    """Test real post with author_name='rachel' sends correct payload"""
    global captured_payloads
    captured_payloads = []
    
    # Subscribe two devices
    device_rachel = "test-payload-rachel"
    device_danya = "test-payload-danya"
    
    for device_id in [device_rachel, device_danya]:
        response = client.post("/api/push/subscribe", json={
            "device_id": device_id,
            "subscription": {
                "endpoint": f"https://test.example.com/push/{device_id}",
                "keys": {"p256dh": "test", "auth": "test"}
            },
            "name": device_id
        })
        assert response.status_code == 200
    
    # Create post from rachel
    response = client.post("/api/posts", json={
        "device_id": device_rachel,
        "text": "Hello from Rachel!",
        "media": [],
        "audio": None,
        "author_name": "rachel"
    })
    assert response.status_code == 200
    
    # Wait a moment for background task (in test client, background tasks run synchronously)
    # But we need to give it a moment
    import time
    time.sleep(0.5)
    
    # Verify payload was captured (should be sent to danya only, not rachel)
    assert len(captured_payloads) >= 1, f"Expected at least 1 payload, got {len(captured_payloads)}"
    
    payload = captured_payloads[0]["payload"]
    print(f"\n📦 Captured payload for real post with author_name='rachel':")
    print(json.dumps(payload, indent=2))
    
    # Verify iteration 5 contract for REAL posts
    assert payload["title"] == "1 new message", f"Expected title='1 new message', got '{payload.get('title')}'"
    assert payload["body"] == "", f"Expected body='', got '{payload.get('body')}'"
    assert payload["author_name"] == "rachel", f"Expected author_name='rachel', got '{payload.get('author_name')}'"
    assert "force_show" not in payload or payload["force_show"] is False, f"Expected NO force_show or force_show=False, got {payload.get('force_show')}"
    assert payload["badge_count"] >= 1, f"Expected badge_count >= 1, got {payload.get('badge_count')}"
    assert payload["tag"] == "danya-rachel-post", f"Expected tag='danya-rachel-post', got '{payload.get('tag')}'"
    
    print("✅ Real post push payload with author_name='rachel' is CORRECT")


def test_real_post_push_empty_author_name(client):
    """Test real post with empty author_name uses 'new message' fallback"""
    global captured_payloads
    captured_payloads = []
    
    # Subscribe two devices
    device_1 = "test-payload-empty-1"
    device_2 = "test-payload-empty-2"
    
    for device_id in [device_1, device_2]:
        response = client.post("/api/push/subscribe", json={
            "device_id": device_id,
            "subscription": {
                "endpoint": f"https://test.example.com/push/{device_id}",
                "keys": {"p256dh": "test", "auth": "test"}
            },
            "name": device_id
        })
        assert response.status_code == 200
    
    # Create post with empty author_name
    response = client.post("/api/posts", json={
        "device_id": device_1,
        "text": "Anonymous message",
        "media": [],
        "audio": None,
        "author_name": ""
    })
    assert response.status_code == 200
    
    # Wait a moment for background task
    import time
    time.sleep(0.5)
    
    # Verify payload was captured
    assert len(captured_payloads) >= 1, f"Expected at least 1 payload, got {len(captured_payloads)}"
    
    payload = captured_payloads[0]["payload"]
    print(f"\n📦 Captured payload for real post with empty author_name:")
    print(json.dumps(payload, indent=2))
    
    # Verify iteration 5 contract - CRITICALLY: author_name should be 'new message', NEVER '🖤'
    assert payload["title"] == "1 new message", f"Expected title='1 new message', got '{payload.get('title')}'"
    assert payload["body"] == "", f"Expected body='', got '{payload.get('body')}'"
    assert payload["author_name"] == "new message", f"Expected author_name='new message' (NEVER '🖤'), got '{payload.get('author_name')}'"
    assert "force_show" not in payload or payload["force_show"] is False, f"Expected NO force_show, got {payload.get('force_show')}"
    assert payload["badge_count"] >= 1, f"Expected badge_count >= 1, got {payload.get('badge_count')}"
    
    print("✅ Real post push payload with empty author_name is CORRECT (uses 'new message', not '🖤')")


if __name__ == "__main__":
    # Run with pytest
    pytest.main([__file__, "-v", "-s"])
