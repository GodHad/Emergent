"""Inspect the raw Whisper verbose_json response shape."""
import asyncio
import os
import tempfile
from pathlib import Path
from dotenv import load_dotenv
from gtts import gTTS

load_dotenv(Path(__file__).parent.parent / "backend" / ".env")
from emergentintegrations.llm.openai import OpenAISpeechToText

async def main():
    tmpdir = Path(tempfile.mkdtemp())
    p = tmpdir / "en.mp3"
    gTTS("Hello world. This is a test of word level timestamps for the chat app.", lang="en").save(str(p))
    stt = OpenAISpeechToText(api_key=os.getenv("EMERGENT_LLM_KEY"))
    with open(p, "rb") as f:
        resp = await stt.transcribe(
            file=f,
            model="whisper-1",
            response_format="verbose_json",
            timestamp_granularities=["word", "segment"],
            language="en",
        )
    print("type:", type(resp))
    print("dir:", [a for a in dir(resp) if not a.startswith("_")])
    print("repr:", repr(resp)[:2000])
    # Try various attributes
    for attr in ("words", "segments", "text", "language", "duration", "model_dump"):
        try:
            val = getattr(resp, attr, None)
            print(f"\n.{attr}:", type(val), "->", repr(val)[:1500])
        except Exception as e:
            print(f".{attr} err:", e)

if __name__ == "__main__":
    asyncio.run(main())
