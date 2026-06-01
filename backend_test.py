"""
Backend API Test Suite for dayna 🖤 rachel

Tests all backend endpoints against the public URL.
"""
import base64
import os
import sys
import tempfile
from pathlib import Path

import requests
from dotenv import load_dotenv

# Load frontend .env to get REACT_APP_BACKEND_URL
load_dotenv(Path(__file__).parent / "frontend" / ".env")
BACKEND_URL = os.environ.get("REACT_APP_BACKEND_URL", "http://localhost:8001")
API_BASE = f"{BACKEND_URL}/api"

print(f"Testing backend at: {API_BASE}\n")


class BackendTester:
    def __init__(self):
        self.tests_run = 0
        self.tests_passed = 0
        self.failures = []

    def test(self, name, method, endpoint, expected_status, data=None, json_data=None, timeout=60):
        """Run a single API test"""
        url = f"{API_BASE}/{endpoint}"
        self.tests_run += 1
        print(f"🔍 Test {self.tests_run}: {name}")
        
        try:
            if method == "GET":
                response = requests.get(url, timeout=timeout)
            elif method == "POST":
                response = requests.post(url, json=json_data, data=data, timeout=timeout)
            else:
                raise ValueError(f"Unsupported method: {method}")

            success = response.status_code == expected_status
            if success:
                self.tests_passed += 1
                print(f"   ✅ PASS - Status: {response.status_code}")
                try:
                    return True, response.json()
                except Exception:
                    return True, response.text
            else:
                print(f"   ❌ FAIL - Expected {expected_status}, got {response.status_code}")
                print(f"   Response: {response.text[:300]}")
                self.failures.append({
                    "test": name,
                    "endpoint": endpoint,
                    "expected": expected_status,
                    "actual": response.status_code,
                    "response": response.text[:500]
                })
                return False, {}

        except Exception as e:
            print(f"   ❌ FAIL - Error: {str(e)}")
            self.failures.append({
                "test": name,
                "endpoint": endpoint,
                "error": str(e)
            })
            return False, {}

    def summary(self):
        """Print test summary"""
        print("\n" + "=" * 70)
        print(f"📊 Test Summary: {self.tests_passed}/{self.tests_run} passed")
        print("=" * 70)
        
        if self.failures:
            print("\n❌ Failed Tests:")
            for i, failure in enumerate(self.failures, 1):
                print(f"\n{i}. {failure.get('test', 'Unknown')}")
                print(f"   Endpoint: {failure.get('endpoint', 'N/A')}")
                if 'error' in failure:
                    print(f"   Error: {failure['error']}")
                else:
                    print(f"   Expected: {failure.get('expected', 'N/A')}, Got: {failure.get('actual', 'N/A')}")
                    if 'response' in failure:
                        print(f"   Response: {failure['response']}")
        
        return self.tests_passed == self.tests_run


def make_test_image_data_url():
    """Create a small test image (1x1 red pixel PNG) as data URL"""
    # 1x1 red pixel PNG
    png_bytes = base64.b64decode(
        "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8DwHwAFBQIAX8jx0gAAAABJRU5ErkJggg=="
    )
    b64 = base64.b64encode(png_bytes).decode()
    return f"data:image/png;base64,{b64}"


def make_test_audio_data_url():
    """Create a minimal test audio file as data URL using gTTS"""
    try:
        from gtts import gTTS
        tmp = Path(tempfile.mkdtemp()) / "test.mp3"
        gTTS(text="Hello test", lang="en").save(str(tmp))
        raw = tmp.read_bytes()
        b64 = base64.b64encode(raw).decode()
        return f"data:audio/mpeg;base64,{b64}"
    except Exception as e:
        print(f"Warning: Could not generate audio with gTTS: {e}")
        # Return a minimal valid MP3 header (silent)
        mp3_bytes = base64.b64decode("//uQxAAAAAAAAAAAAAAAAAAAAAAAWGluZwAAAA8AAAACAAADhAC")
        b64 = base64.b64encode(mp3_bytes).decode()
        return f"data:audio/mpeg;base64,{b64}"


def main():
    tester = BackendTester()
    
    # Test 1: GET /api/ - root endpoint
    print("\n" + "=" * 70)
    print("BACKEND API TESTS")
    print("=" * 70 + "\n")
    
    success, data = tester.test(
        "GET /api/ returns api online message",
        "GET",
        "",
        200
    )
    if success and isinstance(data, dict):
        if "message" in data and "online" in data["message"].lower():
            print(f"   Message: {data['message']}")
        else:
            print(f"   Warning: Unexpected response format: {data}")
    
    # Test 2: POST /api/translate - English to Russian
    success, data = tester.test(
        "POST /api/translate - English to Russian",
        "POST",
        "translate",
        200,
        json_data={"text": "Hello, how are you today?"}
    )
    if success and isinstance(data, dict):
        print(f"   Original: {data.get('original', 'N/A')}")
        print(f"   Translation: {data.get('translation', 'N/A')}")
        print(f"   Original lang: {data.get('original_lang', 'N/A')}")
        print(f"   Translated lang: {data.get('translated_lang', 'N/A')}")
        # Verify it's EN->RU
        if data.get('original_lang') != 'en' or data.get('translated_lang') != 'ru':
            print(f"   ⚠️  Warning: Expected original_lang='en' and translated_lang='ru'")
    
    # Test 3: POST /api/translate - Russian to English
    success, data = tester.test(
        "POST /api/translate - Russian to English",
        "POST",
        "translate",
        200,
        json_data={"text": "Привет, как дела?"}
    )
    if success and isinstance(data, dict):
        print(f"   Original: {data.get('original', 'N/A')}")
        print(f"   Translation: {data.get('translation', 'N/A')}")
        print(f"   Original lang: {data.get('original_lang', 'N/A')}")
        print(f"   Translated lang: {data.get('translated_lang', 'N/A')}")
        # Verify it's RU->EN
        if data.get('original_lang') != 'ru' or data.get('translated_lang') != 'en':
            print(f"   ⚠️  Warning: Expected original_lang='ru' and translated_lang='en'")
    
    # Test 4: POST /api/posts - text-only post with translation
    success, post_data = tester.test(
        "POST /api/posts - text-only post with translation",
        "POST",
        "posts",
        200,
        json_data={
            "device_id": "test-device-backend-1",
            "text": "This is a test post in English.",
            "media": [],
            "audio": None
        }
    )
    if success and isinstance(post_data, dict):
        print(f"   Post ID: {post_data.get('id', 'N/A')}")
        print(f"   Type: {post_data.get('type', 'N/A')}")
        print(f"   Text: {post_data.get('text', 'N/A')[:50]}...")
        print(f"   Translation: {post_data.get('translation', 'N/A')[:50]}...")
        print(f"   Original lang: {post_data.get('original_lang', 'N/A')}")
        print(f"   Translated lang: {post_data.get('translated_lang', 'N/A')}")
        # Verify translation exists
        if not post_data.get('translation'):
            print(f"   ⚠️  Warning: Translation is empty")
    
    # Test 5: GET /api/posts - list all posts
    success, posts = tester.test(
        "GET /api/posts - list all posts oldest-to-newest",
        "GET",
        "posts",
        200
    )
    if success and isinstance(posts, list):
        print(f"   Total posts: {len(posts)}")
        if len(posts) > 0:
            print(f"   First post ID: {posts[0].get('id', 'N/A')}")
            print(f"   Last post ID: {posts[-1].get('id', 'N/A')}")
    
    # Test 6: POST /api/dictate - voice dictation
    audio_url = make_test_audio_data_url()
    success, data = tester.test(
        "POST /api/dictate - voice dictation returns transcribed text",
        "POST",
        "dictate",
        200,
        json_data={"data_url": audio_url, "mime": "audio/mpeg"},
        timeout=120
    )
    if success and isinstance(data, dict):
        print(f"   Text: {data.get('text', 'N/A')}")
        print(f"   Language: {data.get('language', 'N/A')}")
    
    # Test 7: POST /api/transcribe - audio transcription with word timestamps + translation
    success, data = tester.test(
        "POST /api/transcribe - audio with word timestamps + translation",
        "POST",
        "transcribe",
        200,
        json_data={"data_url": audio_url, "mime": "audio/mpeg", "translate": True},
        timeout=120
    )
    if success and isinstance(data, dict):
        print(f"   Text: {data.get('text', 'N/A')}")
        print(f"   Language: {data.get('language', 'N/A')}")
        print(f"   Duration: {data.get('duration', 'N/A')}")
        print(f"   Words count: {len(data.get('words', []))}")
        print(f"   Translation: {data.get('translation', 'N/A')[:50]}...")
        print(f"   Translated lang: {data.get('translated_lang', 'N/A')}")
        print(f"   Translation words count: {len(data.get('translation_words', []))}")
        # Verify word timestamps
        words = data.get('words', [])
        if words and len(words) > 0:
            first_word = words[0]
            print(f"   First word: {first_word}")
            if 'start' not in first_word or 'end' not in first_word:
                print(f"   ⚠️  Warning: Word timestamps missing start/end")
    
    # Test 8: POST /api/posts - image post
    image_url = make_test_image_data_url()
    success, post_data = tester.test(
        "POST /api/posts - image post",
        "POST",
        "posts",
        200,
        json_data={
            "device_id": "test-device-backend-2",
            "text": "",
            "media": [{"kind": "image", "mime": "image/png", "data_url": image_url, "name": "test.png"}],
            "audio": None
        }
    )
    if success and isinstance(post_data, dict):
        print(f"   Post ID: {post_data.get('id', 'N/A')}")
        print(f"   Type: {post_data.get('type', 'N/A')}")
        print(f"   Media count: {len(post_data.get('media', []))}")
        # Verify type is 'image'
        if post_data.get('type') != 'image':
            print(f"   ⚠️  Warning: Expected type='image', got '{post_data.get('type')}'")
    
    # Test 9: POST /api/posts - audio post
    # First transcribe to get audio payload
    success, transcribe_data = tester.test(
        "POST /api/transcribe for audio post (prep)",
        "POST",
        "transcribe",
        200,
        json_data={"data_url": audio_url, "mime": "audio/mpeg", "translate": True},
        timeout=120
    )
    
    if success and isinstance(transcribe_data, dict):
        audio_payload = {
            "data_url": audio_url,
            "mime": "audio/mpeg",
            "duration": transcribe_data.get("duration", 0),
            "language": transcribe_data.get("language"),
            "text": transcribe_data.get("text", ""),
            "translation": transcribe_data.get("translation", ""),
            "translated_lang": transcribe_data.get("translated_lang"),
            "words": transcribe_data.get("words", []),
            "translation_words": transcribe_data.get("translation_words", [])
        }
        
        success, post_data = tester.test(
            "POST /api/posts - audio post with words and translation_words",
            "POST",
            "posts",
            200,
            json_data={
                "device_id": "test-device-backend-3",
                "text": "",
                "media": [],
                "audio": audio_payload
            }
        )
        if success and isinstance(post_data, dict):
            print(f"   Post ID: {post_data.get('id', 'N/A')}")
            print(f"   Type: {post_data.get('type', 'N/A')}")
            audio = post_data.get('audio', {})
            print(f"   Audio text: {audio.get('text', 'N/A')[:50]}...")
            print(f"   Audio words count: {len(audio.get('words', []))}")
            print(f"   Audio translation_words count: {len(audio.get('translation_words', []))}")
            # Verify type is 'audio'
            if post_data.get('type') != 'audio':
                print(f"   ⚠️  Warning: Expected type='audio', got '{post_data.get('type')}'")
    
    # Test 10: POST /api/posts - empty post (should return 400)
    success, data = tester.test(
        "POST /api/posts - empty post returns 400",
        "POST",
        "posts",
        400,
        json_data={
            "device_id": "test-device-backend-4",
            "text": "",
            "media": [],
            "audio": None
        }
    )
    if success:
        print(f"   Correctly rejected empty post")
    
    # ========================================================================
    # WEB PUSH NOTIFICATION TESTS
    # ========================================================================
    print("\n" + "=" * 70)
    print("WEB PUSH NOTIFICATION TESTS")
    print("=" * 70 + "\n")
    
    # Test 11: GET /api/push/vapid-public-key
    success, data = tester.test(
        "GET /api/push/vapid-public-key returns VAPID public key",
        "GET",
        "push/vapid-public-key",
        200
    )
    vapid_key = None
    if success and isinstance(data, dict):
        vapid_key = data.get('key', '')
        print(f"   VAPID key: {vapid_key[:50]}..." if len(vapid_key) > 50 else f"   VAPID key: {vapid_key}")
        if not vapid_key:
            print(f"   ⚠️  Warning: VAPID key is empty")
    
    # Test 12: POST /api/push/subscribe - store subscription
    fake_subscription = {
        "endpoint": "https://fcm.googleapis.com/fcm/send/test-endpoint-1",
        "keys": {
            "p256dh": "BNcRdreALRFXTkOOUHK1EtK2wtaz5Ry4YfYCA_0QTpQtUbVlUls0VJXg7A8u-Ts1XbjhazAkj7I99e8QcYP7DkM=",
            "auth": "tBHItJI5svbpez7KI4CCXg=="
        }
    }
    
    success, data = tester.test(
        "POST /api/push/subscribe stores subscription for device_id",
        "POST",
        "push/subscribe",
        200,
        json_data={
            "device_id": "test-push-device-1",
            "subscription": fake_subscription,
            "name": "Rachel"
        }
    )
    if success and isinstance(data, dict):
        print(f"   Response: {data}")
        if not data.get('ok'):
            print(f"   ⚠️  Warning: Expected ok=True")
    
    # Test 13: GET /api/push/unread/{device_id} - initial unread count should be 0
    success, data = tester.test(
        "GET /api/push/unread/{device_id} returns 0 for new subscription",
        "GET",
        "push/unread/test-push-device-1",
        200
    )
    if success and isinstance(data, dict):
        unread = data.get('unread', -1)
        print(f"   Unread count: {unread}")
        if unread != 0:
            print(f"   ⚠️  Warning: Expected unread=0 for new subscription, got {unread}")
    
    # Test 14: POST /api/push/subscribe - same device_id updates (upsert, no duplicate)
    fake_subscription_updated = {
        "endpoint": "https://fcm.googleapis.com/fcm/send/test-endpoint-1-updated",
        "keys": {
            "p256dh": "BNcRdreALRFXTkOOUHK1EtK2wtaz5Ry4YfYCA_0QTpQtUbVlUls0VJXg7A8u-Ts1XbjhazAkj7I99e8QcYP7DkM=",
            "auth": "tBHItJI5svbpez7KI4CCXg=="
        }
    }
    
    success, data = tester.test(
        "POST /api/push/subscribe with same device_id updates existing (upsert)",
        "POST",
        "push/subscribe",
        200,
        json_data={
            "device_id": "test-push-device-1",
            "subscription": fake_subscription_updated,
            "name": "Rachel Updated"
        }
    )
    if success and isinstance(data, dict):
        print(f"   Response: {data}")
    
    # Test 15: POST /api/push/subscribe - accepts and stores optional 'name' field
    success, data = tester.test(
        "POST /api/push/subscribe accepts and stores optional 'name' field",
        "POST",
        "push/subscribe",
        200,
        json_data={
            "device_id": "test-push-device-2",
            "subscription": {
                "endpoint": "https://fcm.googleapis.com/fcm/send/test-endpoint-2",
                "keys": {
                    "p256dh": "BNcRdreALRFXTkOOUHK1EtK2wtaz5Ry4YfYCA_0QTpQtUbVlUls0VJXg7A8u-Ts1XbjhazAkj7I99e8QcYP7DkM=",
                    "auth": "tBHItJI5svbpez7KI4CCXg=="
                }
            },
            "name": "Danya"
        }
    )
    if success and isinstance(data, dict):
        print(f"   Response: {data}")
    
    # Test 16: POST /api/posts increments unread_count for OTHER devices (not sender)
    # First, clear any existing unread counts
    tester.test(
        "POST /api/push/clear-badge/{device_id} - clear device 1",
        "POST",
        "push/clear-badge/test-push-device-1",
        200
    )
    tester.test(
        "POST /api/push/clear-badge/{device_id} - clear device 2",
        "POST",
        "push/clear-badge/test-push-device-2",
        200
    )
    
    # Now create a post from device-1
    success, post_data = tester.test(
        "POST /api/posts from device-1 (should increment unread for device-2 only)",
        "POST",
        "posts",
        200,
        json_data={
            "device_id": "test-push-device-1",
            "text": "Hello from device 1!",
            "media": [],
            "audio": None
        }
    )
    if success:
        print(f"   Post created: {post_data.get('id', 'N/A')}")
    
    # Wait a moment for background task to complete
    import time
    time.sleep(2)
    
    # Check unread count for device-1 (sender) - should still be 0
    success, data = tester.test(
        "GET /api/push/unread/test-push-device-1 - sender should have unread=0",
        "GET",
        "push/unread/test-push-device-1",
        200
    )
    if success and isinstance(data, dict):
        unread = data.get('unread', -1)
        print(f"   Sender unread count: {unread}")
        if unread != 0:
            print(f"   ⚠️  Warning: Sender should NOT get unread increment, expected 0, got {unread}")
    
    # Check unread count for device-2 (receiver) - should be 1
    success, data = tester.test(
        "GET /api/push/unread/test-push-device-2 - receiver should have unread=1",
        "GET",
        "push/unread/test-push-device-2",
        200
    )
    if success and isinstance(data, dict):
        unread = data.get('unread', -1)
        print(f"   Receiver unread count: {unread}")
        if unread != 1:
            print(f"   ⚠️  Warning: Receiver should have unread=1, got {unread}")
    
    # Test 17: POST /api/push/clear-badge/{device_id} sets unread_count to 0
    success, data = tester.test(
        "POST /api/push/clear-badge/{device_id} sets unread_count to 0",
        "POST",
        "push/clear-badge/test-push-device-2",
        200
    )
    if success and isinstance(data, dict):
        print(f"   Response: {data}")
    
    # Verify unread is now 0
    success, data = tester.test(
        "GET /api/push/unread/test-push-device-2 - after clear should be 0",
        "GET",
        "push/unread/test-push-device-2",
        200
    )
    if success and isinstance(data, dict):
        unread = data.get('unread', -1)
        print(f"   Unread count after clear: {unread}")
        if unread != 0:
            print(f"   ⚠️  Warning: After clear-badge, expected unread=0, got {unread}")
    
    # Test 18: POST /api/posts with empty text but audio - push body fallback
    # Subscribe a third device
    success, data = tester.test(
        "POST /api/push/subscribe - device 3 for fallback test",
        "POST",
        "push/subscribe",
        200,
        json_data={
            "device_id": "test-push-device-3",
            "subscription": {
                "endpoint": "https://fcm.googleapis.com/fcm/send/test-endpoint-3",
                "keys": {
                    "p256dh": "BNcRdreALRFXTkOOUHK1EtK2wtaz5Ry4YfYCA_0QTpQtUbVlUls0VJXg7A8u-Ts1XbjhazAkj7I99e8QcYP7DkM=",
                    "auth": "tBHItJI5svbpez7KI4CCXg=="
                }
            },
            "name": ""
        }
    )
    
    # Clear badge for device 3
    tester.test(
        "POST /api/push/clear-badge/test-push-device-3",
        "POST",
        "push/clear-badge/test-push-device-3",
        200
    )
    
    # Create audio post with empty text from device-3
    if transcribe_data:
        audio_payload = {
            "data_url": audio_url,
            "mime": "audio/mpeg",
            "duration": transcribe_data.get("duration", 0),
            "language": transcribe_data.get("language"),
            "text": transcribe_data.get("text", ""),
            "translation": transcribe_data.get("translation", ""),
            "translated_lang": transcribe_data.get("translated_lang"),
            "words": transcribe_data.get("words", []),
            "translation_words": transcribe_data.get("translation_words", [])
        }
        
        success, post_data = tester.test(
            "POST /api/posts - audio with empty text (fallback message test)",
            "POST",
            "posts",
            200,
            json_data={
                "device_id": "test-push-device-3",
                "text": "",
                "media": [],
                "audio": audio_payload
            }
        )
        if success:
            print(f"   Audio post created: {post_data.get('id', 'N/A')}")
            print(f"   Note: Push body should fallback to 'sent an audio note' message")
        
        time.sleep(2)
        
        # Check that other devices got the notification (unread incremented)
        success, data = tester.test(
            "GET /api/push/unread/test-push-device-1 - should increment after audio post",
            "GET",
            "push/unread/test-push-device-1",
            200
        )
        if success and isinstance(data, dict):
            unread = data.get('unread', -1)
            print(f"   Device-1 unread after audio post: {unread}")
    
    # Test 19: POST /api/posts with empty text but image - push body fallback
    tester.test(
        "POST /api/push/clear-badge/test-push-device-1",
        "POST",
        "push/clear-badge/test-push-device-1",
        200
    )
    
    success, post_data = tester.test(
        "POST /api/posts - image with empty text (fallback message test)",
        "POST",
        "posts",
        200,
        json_data={
            "device_id": "test-push-device-1",
            "text": "",
            "media": [{"kind": "image", "mime": "image/png", "data_url": image_url, "name": "test.png"}],
            "audio": None
        }
    )
    if success:
        print(f"   Image post created: {post_data.get('id', 'N/A')}")
        print(f"   Note: Push body should fallback to 'sent a photo' message")
    
    time.sleep(2)
    
    # Check that device-3 got the notification
    success, data = tester.test(
        "GET /api/push/unread/test-push-device-3 - should increment after image post",
        "GET",
        "push/unread/test-push-device-3",
        200
    )
    if success and isinstance(data, dict):
        unread = data.get('unread', -1)
        print(f"   Device-3 unread after image post: {unread}")
        if unread < 1:
            print(f"   ⚠️  Warning: Expected unread >= 1, got {unread}")
    
    # Test 20: POST /api/push/unsubscribe/{device_id} removes subscription
    success, data = tester.test(
        "POST /api/push/unsubscribe/{device_id} removes subscription",
        "POST",
        "push/unsubscribe/test-push-device-3",
        200
    )
    if success and isinstance(data, dict):
        print(f"   Response: {data}")
        removed = data.get('removed', 0)
        print(f"   Removed count: {removed}")
        if removed != 1:
            print(f"   ⚠️  Warning: Expected removed=1, got {removed}")
    
    # Verify device-3 is unsubscribed (unread endpoint should still work but return 0)
    success, data = tester.test(
        "GET /api/push/unread/test-push-device-3 - after unsubscribe should return 0",
        "GET",
        "push/unread/test-push-device-3",
        200
    )
    if success and isinstance(data, dict):
        unread = data.get('unread', -1)
        print(f"   Unread count after unsubscribe: {unread}")
        if unread != 0:
            print(f"   Note: Unsubscribed device returns unread={unread}")
    
    # Print summary
    all_passed = tester.summary()
    
    return 0 if all_passed else 1


if __name__ == "__main__":
    sys.exit(main())
