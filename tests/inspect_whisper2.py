"""Try Whisper word timestamps via direct litellm call."""
import asyncio, os, tempfile
from pathlib import Path
from dotenv import load_dotenv
from gtts import gTTS
load_dotenv(Path(__file__).parent.parent / "backend" / ".env")
import litellm
from litellm import atranscription

KEY = os.getenv("EMERGENT_LLM_KEY")
PROXY = os.getenv("INTEGRATION_PROXY_URL", "https://integrations.emergentagent.com") + "/llm"

async def main():
    tmp = Path(tempfile.mkdtemp()) / "en.mp3"
    gTTS("Hello world this is a test of word level timestamps", lang="en").save(str(tmp))

    print("--- Try 1: timestamp_granularities=['word'] only ---")
    with open(tmp, "rb") as f:
        resp = await atranscription(
            model="openai/whisper-1",
            file=f,
            api_key=KEY,
            api_base=PROXY,
            custom_llm_provider="openai",
            response_format="verbose_json",
            timestamp_granularities=["word"],
            language="en",
        )
    print("words:", getattr(resp, "words", None))
    print("segments len:", len(getattr(resp, "segments", []) or []))
    print("raw repr:", repr(resp)[:800])

    print("\n--- Try 2: with extra_body ---")
    with open(tmp, "rb") as f:
        resp2 = await atranscription(
            model="openai/whisper-1",
            file=f,
            api_key=KEY,
            api_base=PROXY,
            custom_llm_provider="openai",
            response_format="verbose_json",
            language="en",
            extra_body={"timestamp_granularities[]": ["word", "segment"]},
        )
    print("words:", getattr(resp2, "words", None))

    print("\n--- Try 3: extra_body with timestamp_granularities key ---")
    with open(tmp, "rb") as f:
        resp3 = await atranscription(
            model="openai/whisper-1",
            file=f,
            api_key=KEY,
            api_base=PROXY,
            custom_llm_provider="openai",
            response_format="verbose_json",
            language="en",
            extra_body={"timestamp_granularities": ["word"]},
        )
    print("words:", getattr(resp3, "words", None))


if __name__ == "__main__":
    asyncio.run(main())
