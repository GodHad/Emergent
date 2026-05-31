"""Test the /api/transcribe and audio post flow end-to-end against the live backend."""
import asyncio
import base64
import json
import os
import sys
import tempfile
from pathlib import Path

import requests
from gtts import gTTS
from dotenv import load_dotenv

load_dotenv(Path(__file__).parent.parent / "frontend" / ".env")
BACKEND = os.environ.get("REACT_APP_BACKEND_URL", "http://localhost:8001")
API = BACKEND.rstrip("/") + "/api"


def make_audio(text, lang="en"):
    tmp = Path(tempfile.mkdtemp()) / f"speech.mp3"
    gTTS(text=text, lang=lang).save(str(tmp))
    raw = tmp.read_bytes()
    b64 = base64.b64encode(raw).decode()
    return f"data:audio/mpeg;base64,{b64}", len(raw)


def main():
    print("Backend:", API)
    r = requests.get(API + "/")
    print("GET /:", r.status_code, r.text[:200])

    # 1) Transcribe an English audio
    data_url, sz = make_audio("Hello darling, this is a beautiful morning together.", "en")
    print(f"\nAudio bytes: {sz}")
    r = requests.post(API + "/transcribe", json={"data_url": data_url, "mime": "audio/mpeg", "translate": True}, timeout=120)
    print("Transcribe status:", r.status_code)
    if r.ok:
        data = r.json()
        print("  text:", data["text"])
        print("  language:", data["language"])
        print("  duration:", data["duration"])
        print("  words count:", len(data["words"]))
        if data["words"]:
            print("  first word:", data["words"][0])
        print("  translation:", data["translation"])
        print("  translated_lang:", data["translated_lang"])
        print("  translation_words count:", len(data["translation_words"]))
        if data["translation_words"]:
            print("  first translated word:", data["translation_words"][0])
    else:
        print("ERROR:", r.text[:400])
        return

    # 2) Dictate
    print("\n--- Dictate test ---")
    data_url, _ = make_audio("This is voice dictation working great today.", "en")
    r = requests.post(API + "/dictate", json={"data_url": data_url, "mime": "audio/mpeg"}, timeout=120)
    print("Dictate status:", r.status_code, r.json() if r.ok else r.text[:200])

    # 3) Create an audio post (use the transcribe response as audio payload)
    print("\n--- Create audio post ---")
    transcribe = requests.post(API + "/transcribe", json={"data_url": data_url, "mime": "audio/mpeg", "translate": True}, timeout=120).json()
    audio_payload = {
        "data_url": data_url,
        "mime": "audio/mpeg",
        "duration": transcribe["duration"],
        "language": transcribe["language"],
        "text": transcribe["text"],
        "translation": transcribe["translation"],
        "translated_lang": transcribe["translated_lang"],
        "words": transcribe["words"],
        "translation_words": transcribe["translation_words"],
    }
    r = requests.post(API + "/posts", json={"device_id": "test-device-1", "text": "", "media": [], "audio": audio_payload}, timeout=60)
    print("Create audio post:", r.status_code)
    if r.ok:
        post = r.json()
        print("  id:", post["id"])
        print("  type:", post["type"])
        print("  audio.text:", post["audio"]["text"])
        print("  audio.words count:", len(post["audio"]["words"]))

    # 4) Get posts
    r = requests.get(API + "/posts")
    posts = r.json()
    print(f"\nTotal posts: {len(posts)}")
    types = [p["type"] for p in posts]
    print("Post types:", types)


if __name__ == "__main__":
    main()
