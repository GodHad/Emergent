"""
Debug script to check why unread count is not incrementing
"""
import os
import time
from pathlib import Path

import requests
from dotenv import load_dotenv

# Load frontend .env to get REACT_APP_BACKEND_URL
load_dotenv(Path(__file__).parent / "frontend" / ".env")
BACKEND_URL = os.environ.get("REACT_APP_BACKEND_URL", "http://localhost:8001")
API_BASE = f"{BACKEND_URL}/api"

print(f"Testing backend at: {API_BASE}\n")

# Create two test devices
fake_subscription_1 = {
    "endpoint": "https://fcm.googleapis.com/fcm/send/debug-device-1",
    "keys": {
        "p256dh": "BNcRdreALRFXTkOOUHK1EtK2wtaz5Ry4YfYCA_0QTpQtUbVlUls0VJXg7A8u-Ts1XbjhazAkj7I99e8QcYP7DkM=",
        "auth": "tBHItJI5svbpez7KI4CCXg=="
    }
}

fake_subscription_2 = {
    "endpoint": "https://fcm.googleapis.com/fcm/send/debug-device-2",
    "keys": {
        "p256dh": "BNcRdreALRFXTkOOUHK1EtK2wtaz5Ry4YfYCA_0QTpQtUbVlUls0VJXg7A8u-Ts1XbjhazAkj7I99e8QcYP7DkM=",
        "auth": "tBHItJI5svbpez7KI4CCXg=="
    }
}

print("1. Creating subscriptions...")
resp1 = requests.post(f"{API_BASE}/push/subscribe", json={
    "device_id": "debug-device-1",
    "subscription": fake_subscription_1,
    "name": "Debug Device 1"
})
print(f"   Device 1: {resp1.status_code} - {resp1.json()}")

resp2 = requests.post(f"{API_BASE}/push/subscribe", json={
    "device_id": "debug-device-2",
    "subscription": fake_subscription_2,
    "name": "Debug Device 2"
})
print(f"   Device 2: {resp2.status_code} - {resp2.json()}")

print("\n2. Clearing badge counts...")
requests.post(f"{API_BASE}/push/clear-badge/debug-device-1")
requests.post(f"{API_BASE}/push/clear-badge/debug-device-2")

print("\n3. Checking initial unread counts...")
resp = requests.get(f"{API_BASE}/push/unread/debug-device-1")
print(f"   Device 1 unread: {resp.json().get('unread')}")
resp = requests.get(f"{API_BASE}/push/unread/debug-device-2")
print(f"   Device 2 unread: {resp.json().get('unread')}")

print("\n4. Creating post from device-1...")
resp = requests.post(f"{API_BASE}/posts", json={
    "device_id": "debug-device-1",
    "text": "Test message from device 1",
    "media": [],
    "audio": None,
    "author_name": "Test"
})
print(f"   Post created: {resp.status_code} - {resp.json().get('id')}")

print("\n5. Waiting 5 seconds for background task...")
time.sleep(5)

print("\n6. Checking unread counts after post...")
resp = requests.get(f"{API_BASE}/push/unread/debug-device-1")
device1_unread = resp.json().get('unread')
print(f"   Device 1 (sender) unread: {device1_unread} (should be 0)")

resp = requests.get(f"{API_BASE}/push/unread/debug-device-2")
device2_unread = resp.json().get('unread')
print(f"   Device 2 (receiver) unread: {device2_unread} (should be 1)")

if device2_unread == 1:
    print("\n✅ SUCCESS: Unread count incremented correctly!")
else:
    print(f"\n❌ FAIL: Device 2 unread is {device2_unread}, expected 1")
    print("\nPossible reasons:")
    print("  - Background task not running")
    print("  - Background task failing silently")
    print("  - Push delivery failing and preventing unread increment")
    print("  - Database issue")

print("\n7. Cleanup...")
# Get all posts and delete debug posts
resp = requests.get(f"{API_BASE}/posts")
posts = resp.json()
debug_posts = [p for p in posts if p.get('device_id', '').startswith('debug-device')]
print(f"   Found {len(debug_posts)} debug posts to clean up")
for post in debug_posts:
    post_id = post.get('id')
    if post_id:
        requests.delete(f"{API_BASE}/posts/{post_id}")
        print(f"   Deleted post {post_id}")

requests.post(f"{API_BASE}/push/unsubscribe/debug-device-1")
requests.post(f"{API_BASE}/push/unsubscribe/debug-device-2")
print("   Unsubscribed devices")
