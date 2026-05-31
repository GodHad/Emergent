"""
POC Test Script for dayna 🖤 rachel app.

Validates the CORE risky integrations in isolation BEFORE building the app:

1) Translation EN <-> RU using Emergent Universal LLM Key (Gemini)
2) OpenAI Whisper STT with WORD-LEVEL TIMESTAMPS (for synced playback)
3) Basic Whisper STT for voice dictation use case

Test data is generated on the fly using gTTS so the test is self-contained.
"""

import asyncio
import os
import sys
import tempfile
from pathlib import Path
from dotenv import load_dotenv
from gtts import gTTS

# Load env from backend .env
BACKEND_ENV = Path(__file__).parent.parent / "backend" / ".env"
load_dotenv(BACKEND_ENV)

EMERGENT_LLM_KEY = os.getenv("EMERGENT_LLM_KEY")
assert EMERGENT_LLM_KEY, "EMERGENT_LLM_KEY missing from backend/.env"

from emergentintegrations.llm.chat import LlmChat, UserMessage
from emergentintegrations.llm.openai import OpenAISpeechToText


# ---------------------------------------------------------------------------
# Test data generation (gTTS)
# ---------------------------------------------------------------------------

def generate_test_audio(text: str, lang: str, out_path: Path) -> Path:
    """Generate an MP3 file with the given text using gTTS."""
    tts = gTTS(text=text, lang=lang, slow=False)
    tts.save(str(out_path))
    return out_path


# ---------------------------------------------------------------------------
# Test 1: Translation EN <-> RU via Emergent LLM (auto-detect)
# ---------------------------------------------------------------------------

TRANSLATION_SYSTEM = (
    "You are a strict translator between English and Russian. "
    "Given any input text, detect whether it is English or Russian, "
    "and output ONLY the translation in the OTHER language. "
    "Do NOT include the original text, do NOT include any quotes, "
    "do NOT include language labels or commentary. Just the translated text."
)


async def translate(text: str, session_id: str = "translate-test") -> str:
    chat = LlmChat(
        api_key=EMERGENT_LLM_KEY,
        session_id=session_id,
        system_message=TRANSLATION_SYSTEM,
    ).with_model("gemini", "gemini-2.5-flash")
    resp = await chat.send_message(UserMessage(text=text))
    return resp.strip()


async def test_translation():
    print("\n" + "=" * 70)
    print("TEST 1: Translation EN <-> RU via Emergent LLM (Gemini)")
    print("=" * 70)

    en_input = "Hello, how are you today? I love you very much."
    ru_input = "Привет, как дела сегодня? Я очень тебя люблю."

    en_to_ru = await translate(en_input, "t-en2ru")
    print(f"\n[EN -> RU]")
    print(f"  Input : {en_input}")
    print(f"  Output: {en_to_ru}")
    assert en_to_ru, "Empty translation EN->RU"
    # Sanity: result should contain Cyrillic characters
    has_cyrillic = any("\u0400" <= ch <= "\u04ff" for ch in en_to_ru)
    assert has_cyrillic, f"EN->RU translation does not contain Cyrillic: {en_to_ru!r}"

    ru_to_en = await translate(ru_input, "t-ru2en")
    print(f"\n[RU -> EN]")
    print(f"  Input : {ru_input}")
    print(f"  Output: {ru_to_en}")
    assert ru_to_en, "Empty translation RU->EN"
    has_latin = any("a" <= ch.lower() <= "z" for ch in ru_to_en)
    assert has_latin, f"RU->EN translation does not contain Latin chars: {ru_to_en!r}"

    print("\n[PASS] Translation EN <-> RU works.")
    return True


# ---------------------------------------------------------------------------
# Test 2 + 3: Whisper STT with word-level timestamps & dictation
# ---------------------------------------------------------------------------

async def transcribe_with_words(audio_path: Path, language: str | None = None):
    """Call Whisper with word-level timestamps via Emergent key."""
    stt = OpenAISpeechToText(api_key=EMERGENT_LLM_KEY)
    with open(audio_path, "rb") as f:
        kwargs = dict(
            file=f,
            model="whisper-1",
            response_format="verbose_json",
            timestamp_granularities=["word"],
            temperature=0.0,
        )
        if language:
            kwargs["language"] = language
        resp = await stt.transcribe(**kwargs)
    return resp


async def test_whisper_word_timestamps():
    print("\n" + "=" * 70)
    print("TEST 2: Whisper STT with WORD-LEVEL TIMESTAMPS")
    print("=" * 70)

    tmpdir = Path(tempfile.mkdtemp(prefix="poc_audio_"))
    en_audio = generate_test_audio(
        "Hello world. This is a test of word level timestamps for the chat app.",
        "en",
        tmpdir / "en.mp3",
    )
    ru_audio = generate_test_audio(
        "Привет мир. Это тест для приложения чата.",
        "ru",
        tmpdir / "ru.mp3",
    )

    # --- English audio ---
    print("\n[EN audio] -> Whisper verbose_json with word timestamps")
    en_resp = await transcribe_with_words(en_audio, language="en")
    en_text = getattr(en_resp, "text", None) or en_resp.get("text", "") if isinstance(en_resp, dict) else getattr(en_resp, "text", "")
    print(f"  Transcript: {en_text}")
    words = _extract_words(en_resp)
    print(f"  Words count: {len(words)}")
    if words:
        print(f"  First 3 words: {words[:3]}")
        print(f"  Last 3 words : {words[-3:]}")
    assert en_text, "Empty EN transcript"
    assert len(words) >= 5, f"Too few words returned ({len(words)})"
    # Monotonic timestamps
    starts = [w["start"] for w in words]
    assert starts == sorted(starts), "Word start timestamps are not monotonic"
    # Coverage check: last word end should be > 0
    assert words[-1]["end"] > 0, "Last word end should be > 0"

    # --- Russian audio ---
    print("\n[RU audio] -> Whisper verbose_json with word timestamps")
    ru_resp = await transcribe_with_words(ru_audio, language="ru")
    ru_text = getattr(ru_resp, "text", "")
    print(f"  Transcript: {ru_text}")
    ru_words = _extract_words(ru_resp)
    print(f"  Words count: {len(ru_words)}")
    if ru_words:
        print(f"  First 3 words: {ru_words[:3]}")
    assert ru_text, "Empty RU transcript"
    assert any("\u0400" <= ch <= "\u04ff" for ch in ru_text), "RU transcript not Cyrillic"
    assert len(ru_words) >= 3, f"Too few RU words returned ({len(ru_words)})"

    # --- Auto-detect (no language hint) ---
    print("\n[EN audio] -> Whisper (auto-detect language)")
    auto_resp = await transcribe_with_words(en_audio, language=None)
    auto_lang = getattr(auto_resp, "language", "")
    print(f"  Detected language: {auto_lang}")
    print(f"  Transcript: {getattr(auto_resp, 'text', '')}")

    print("\n[PASS] Whisper word-level timestamps work for EN and RU.")
    return True


async def test_whisper_dictation():
    print("\n" + "=" * 70)
    print("TEST 3: Whisper STT for voice dictation (plain transcript)")
    print("=" * 70)

    tmpdir = Path(tempfile.mkdtemp(prefix="poc_dict_"))
    audio = generate_test_audio(
        "This is voice dictation for the composer input.",
        "en",
        tmpdir / "dict.mp3",
    )

    stt = OpenAISpeechToText(api_key=EMERGENT_LLM_KEY)
    with open(audio, "rb") as f:
        resp = await stt.transcribe(
            file=f,
            model="whisper-1",
            response_format="json",
        )
    text = getattr(resp, "text", "")
    print(f"  Transcript: {text}")
    assert text, "Empty dictation transcript"
    assert "dictation" in text.lower() or "voice" in text.lower(), (
        f"Dictation transcript missing expected keywords: {text!r}"
    )
    print("\n[PASS] Whisper dictation works.")
    return True


def _extract_words(resp):
    """Normalize Whisper verbose_json response to a list of {word,start,end}."""
    # Try attribute access first (pydantic-like object)
    words = getattr(resp, "words", None)
    if words is None and isinstance(resp, dict):
        words = resp.get("words")
    if not words:
        # Maybe under segments
        segments = getattr(resp, "segments", None)
        if segments is None and isinstance(resp, dict):
            segments = resp.get("segments")
        words = []
        if segments:
            for seg in segments:
                seg_words = getattr(seg, "words", None) or (seg.get("words") if isinstance(seg, dict) else None) or []
                for w in seg_words:
                    words.append(_word_to_dict(w))
        return words
    # Normalize objects to dicts
    return [_word_to_dict(w) for w in words]


def _word_to_dict(w):
    if isinstance(w, dict):
        return {"word": w.get("word") or w.get("text") or "", "start": w.get("start", 0), "end": w.get("end", 0)}
    return {
        "word": getattr(w, "word", None) or getattr(w, "text", "") or "",
        "start": float(getattr(w, "start", 0) or 0),
        "end": float(getattr(w, "end", 0) or 0),
    }


# ---------------------------------------------------------------------------
# Main runner
# ---------------------------------------------------------------------------

async def main():
    results = {}
    try:
        results["translation"] = await test_translation()
    except Exception as e:
        print(f"\n[FAIL] Translation test: {e}")
        results["translation"] = False

    try:
        results["whisper_words"] = await test_whisper_word_timestamps()
    except Exception as e:
        print(f"\n[FAIL] Whisper word-timestamps test: {e}")
        import traceback; traceback.print_exc()
        results["whisper_words"] = False

    try:
        results["whisper_dictation"] = await test_whisper_dictation()
    except Exception as e:
        print(f"\n[FAIL] Whisper dictation test: {e}")
        import traceback; traceback.print_exc()
        results["whisper_dictation"] = False

    print("\n" + "=" * 70)
    print("POC RESULTS")
    print("=" * 70)
    for k, v in results.items():
        print(f"  {k:20s}: {'PASS' if v else 'FAIL'}")

    if all(results.values()):
        print("\nAll core flows PASS. Safe to proceed with app build.")
        return 0
    print("\nOne or more flows FAILED. Do not proceed.")
    return 1


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
