"""
dayna ❤ rachel — backend (FastAPI + MongoDB)

No authentication. The site is link-only.
No end-to-end encryption. Posts are stored and returned as-is.
A silent `device_id` (client-generated, stored in browser localStorage) is
attached to each post so the frontend can render right/left alignment.

Features:
  - GET  /api/posts            list posts oldest -> newest
  - POST /api/posts            create a post (text / image / video / audio)
  - POST /api/translate        EN <-> RU auto-detect translation
  - POST /api/transcribe       Whisper word-level timestamps + translation (audio post)
  - POST /api/dictate          Whisper plain-text transcription (composer dictation)
"""
from __future__ import annotations

import asyncio
import base64
import io
import json
import logging
import os
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Literal, Optional, Tuple

from dotenv import load_dotenv
from fastapi import APIRouter, BackgroundTasks, FastAPI, HTTPException
from motor.motor_asyncio import AsyncIOMotorClient
from pydantic import BaseModel, ConfigDict, Field
from py_vapid import Vapid01
from pywebpush import WebPushException, webpush
from starlette.middleware.cors import CORSMiddleware

from emergentintegrations.llm.chat import LlmChat, UserMessage
from emergentintegrations.llm.openai import OpenAISpeechToText

# ---------------------------------------------------------------------------
# Environment
# ---------------------------------------------------------------------------
ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / ".env")

MONGO_URL = os.environ["MONGO_URL"]
DB_NAME = os.environ["DB_NAME"]
EMERGENT_LLM_KEY = os.environ.get("EMERGENT_LLM_KEY") or ""
VAPID_PUBLIC_KEY = os.environ.get("VAPID_PUBLIC_KEY", "").strip()
VAPID_PRIVATE_KEY = os.environ.get("VAPID_PRIVATE_KEY", "").strip()
VAPID_CONTACT_EMAIL = (
    os.environ.get("VAPID_CONTACT_EMAIL") or "mailto:hi@danya-rachel.app"
)

if not EMERGENT_LLM_KEY:
    logging.warning("EMERGENT_LLM_KEY missing — translation/STT will fail until set.")
if not VAPID_PUBLIC_KEY or not VAPID_PRIVATE_KEY:
    logging.warning("VAPID keys missing — push notifications will be no-op.")

# Build a Vapid01 instance from our raw base64url-encoded private key string.
# pywebpush will NOT accept a raw base64url private key directly (it expects
# either a PEM-encoded PKCS8 file or a Vapid object), so we eagerly wrap it
# here once at startup. If parsing fails we log a clear error and disable
# push delivery rather than crashing on every post.
VAPID_INSTANCE: Optional[Vapid01] = None
# IMPORTANT: We derive the public key FROM the private key at runtime instead
# of trusting the VAPID_PUBLIC_KEY env var. The two env vars can drift out of
# sync (e.g. across forks, manual edits, or accidental copy from a different
# keypair) — and when they do, Apple Push rejects every push with
# `VapidPkHashMismatch` because the subscription's stored public key doesn't
# match the signature's derived public key. Deriving guarantees the JWT we
# sign always matches the public key the frontend subscribed with.
DERIVED_VAPID_PUBLIC_KEY: Optional[str] = None

if VAPID_PRIVATE_KEY:
    try:
        VAPID_INSTANCE = Vapid01.from_raw(private_raw=VAPID_PRIVATE_KEY.encode("utf-8"))
        # Derive the matching public key (uncompressed EC point → base64url).
        import base64 as _base64

        from cryptography.hazmat.primitives import serialization as _ser
        from cryptography.hazmat.primitives.asymmetric import ec as _ec

        def _b64url_decode(s: str) -> bytes:
            return _base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))

        _priv_int = int.from_bytes(_b64url_decode(VAPID_PRIVATE_KEY), "big")
        _priv_key = _ec.derive_private_key(_priv_int, _ec.SECP256R1())
        _pub_bytes = _priv_key.public_key().public_bytes(
            encoding=_ser.Encoding.X962,
            format=_ser.PublicFormat.UncompressedPoint,
        )
        DERIVED_VAPID_PUBLIC_KEY = (
            _base64.urlsafe_b64encode(_pub_bytes).rstrip(b"=").decode()
        )
        if VAPID_PUBLIC_KEY and VAPID_PUBLIC_KEY.rstrip("=") != DERIVED_VAPID_PUBLIC_KEY.rstrip("="):
            logging.warning(
                "VAPID_PUBLIC_KEY env var doesn't match the derived public "
                "key from VAPID_PRIVATE_KEY. Ignoring env var and using "
                "the derived value (env=%s..., derived=%s...) — this avoids "
                "Apple's VapidPkHashMismatch error.",
                VAPID_PUBLIC_KEY[:16],
                DERIVED_VAPID_PUBLIC_KEY[:16],
            )
    except Exception as exc:  # noqa: BLE001
        logging.error(
            "Failed to load VAPID_PRIVATE_KEY (raw base64url expected): %s. "
            "Push notifications will be DISABLED until this is fixed.",
            exc,
        )
        VAPID_INSTANCE = None
        DERIVED_VAPID_PUBLIC_KEY = None

# ---------------------------------------------------------------------------
# Mongo
# ---------------------------------------------------------------------------
client = AsyncIOMotorClient(MONGO_URL)
db = client[DB_NAME]
posts_col = db["posts"]
push_subs_col = db["push_subscriptions"]

# ---------------------------------------------------------------------------
# Logger
# ---------------------------------------------------------------------------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger("dayna-rachel")

# ---------------------------------------------------------------------------
# Models
# ---------------------------------------------------------------------------
PostType = Literal["text", "image", "video", "audio", "mixed"]


class MediaItem(BaseModel):
    model_config = ConfigDict(extra="ignore")
    kind: Literal["image", "video"]
    mime: str
    # data_url is a self-contained base64 string  data:<mime>;base64,XXXX
    data_url: str
    name: Optional[str] = None


class WordTs(BaseModel):
    word: str
    start: float
    end: float


class AudioPayload(BaseModel):
    model_config = ConfigDict(extra="ignore")
    mime: str
    data_url: str  # data:audio/...;base64,...
    duration: float
    language: Optional[str] = None
    text: str = ""
    translation: str = ""
    translated_lang: Optional[str] = None
    words: List[WordTs] = []
    translation_words: List[WordTs] = []  # parallel word array for translation


class Post(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    device_id: str
    type: PostType = "text"
    text: str = ""               # original text (may be empty for image/video/audio-only)
    translation: str = ""        # translated text (other language)
    original_lang: Optional[str] = None  # 'en' or 'ru'
    translated_lang: Optional[str] = None  # 'en' or 'ru'
    media: List[MediaItem] = []
    audio: Optional[AudioPayload] = None
    # Optional human-readable name the sending device chose ("danya" or "rachel").
    # When set, the receiver's push-notification banner uses it as the title so
    # the recipient sees who the new message is from. Empty string means the
    # sender hasn't picked an identity yet and we fall back to the heart glyph.
    author_name: str = ""
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class PostCreate(BaseModel):
    model_config = ConfigDict(extra="ignore")
    device_id: str
    text: str = ""
    media: List[MediaItem] = []
    audio: Optional[AudioPayload] = None
    author_name: str = ""


class TranslateRequest(BaseModel):
    text: str


class TranslateResponse(BaseModel):
    original: str
    translation: str
    original_lang: str
    translated_lang: str


class TranscribeRequest(BaseModel):
    # data:audio/webm;base64,XXXX  OR raw base64 string with mime hint
    data_url: str
    mime: Optional[str] = None
    translate: bool = True  # also produce translation + word-aligned translation


class DictateRequest(BaseModel):
    data_url: str
    mime: Optional[str] = None


class TranscribeResponse(BaseModel):
    text: str
    language: str
    duration: float
    words: List[WordTs]
    translation: str = ""
    translated_lang: Optional[str] = None
    translation_words: List[WordTs] = []


# --- Push notifications --------------------------------------------------
class PushSubscribeRequest(BaseModel):
    """Browser-generated PushSubscription JSON shipped to the server."""

    model_config = ConfigDict(extra="ignore")
    device_id: str
    subscription: Dict[str, Any]  # endpoint + keys (p256dh, auth)
    name: str = ""  # display name used in notification body


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
_CYRILLIC = set(range(0x0400, 0x04FF + 1))


def detect_lang(text: str) -> str:
    """Cheap heuristic: any cyrillic chars -> ru, else en."""
    for ch in text:
        if ord(ch) in _CYRILLIC:
            return "ru"
    return "en"


def other_lang(lang: str) -> str:
    return "ru" if lang == "en" else "en"


TRANSLATION_SYSTEM = (
    "You are a strict translator between English and Russian. "
    "Given any input text, detect whether it is English or Russian, "
    "and output ONLY the translation in the OTHER language. "
    "Do NOT include the original text, do NOT include any quotes, "
    "do NOT include language labels or commentary. Just the translated text."
)


async def llm_translate(text: str) -> str:
    if not text.strip():
        return ""
    chat = LlmChat(
        api_key=EMERGENT_LLM_KEY,
        session_id=f"tx-{uuid.uuid4()}",
        system_message=TRANSLATION_SYSTEM,
    ).with_model("gemini", "gemini-2.5-flash")
    resp = await chat.send_message(UserMessage(text=text))
    return (resp or "").strip()


def _data_url_to_bytes(data_url: str) -> tuple[bytes, str]:
    """Parse a data: URL, return (bytes, mime).  Also accepts raw base64."""
    if data_url.startswith("data:"):
        header, _, b64 = data_url.partition(",")
        mime = header.split(";")[0][5:] or "audio/webm"
    else:
        b64 = data_url
        mime = "audio/webm"
    raw = base64.b64decode(b64)
    return raw, mime


def _mime_to_ext(mime: str) -> str:
    mapping = {
        "audio/webm": "webm",
        "audio/ogg": "ogg",
        "audio/wav": "wav",
        "audio/x-wav": "wav",
        "audio/mpeg": "mp3",
        "audio/mp3": "mp3",
        "audio/mp4": "mp4",
        "audio/m4a": "m4a",
        "audio/x-m4a": "m4a",
    }
    return mapping.get(mime.lower(), "webm")


class _NamedBytesIO(io.BytesIO):
    """BytesIO with a `.name` attribute so litellm/openai can infer mime."""

    def __init__(self, data: bytes, name: str) -> None:
        super().__init__(data)
        self.name = name


async def whisper_transcribe(data_url: str, with_words: bool) -> dict[str, Any]:
    """Transcribe audio. If with_words=True, request word timestamps."""
    raw, mime = _data_url_to_bytes(data_url)
    ext = _mime_to_ext(mime)
    bio = _NamedBytesIO(raw, name=f"audio-{uuid.uuid4().hex}.{ext}")

    stt = OpenAISpeechToText(api_key=EMERGENT_LLM_KEY)
    kwargs: dict[str, Any] = {
        "file": bio,
        "model": "whisper-1",
        "response_format": "verbose_json" if with_words else "json",
        "temperature": 0.0,
    }
    if with_words:
        kwargs["timestamp_granularities"] = ["word"]

    resp = await stt.transcribe(**kwargs)

    text = getattr(resp, "text", "") or ""
    language = getattr(resp, "language", "") or ""
    duration = float(getattr(resp, "duration", 0) or 0)
    raw_words = getattr(resp, "words", None) or []
    words: list[dict[str, Any]] = []
    for w in raw_words:
        if isinstance(w, dict):
            words.append(
                {
                    "word": w.get("word") or w.get("text") or "",
                    "start": float(w.get("start", 0) or 0),
                    "end": float(w.get("end", 0) or 0),
                }
            )
        else:
            words.append(
                {
                    "word": getattr(w, "word", None) or getattr(w, "text", "") or "",
                    "start": float(getattr(w, "start", 0) or 0),
                    "end": float(getattr(w, "end", 0) or 0),
                }
            )
    return {
        "text": text.strip(),
        "language": _whisper_lang_to_code(language),
        "duration": duration,
        "words": words,
    }


def _whisper_lang_to_code(lang: str) -> str:
    if not lang:
        return ""
    lang = lang.lower()
    if lang.startswith("en") or lang == "english":
        return "en"
    if lang.startswith("ru") or lang == "russian":
        return "ru"
    return lang[:2]


async def translate_words(words: list[dict[str, Any]], target_lang: str) -> list[dict[str, Any]]:
    """Produce a parallel list of translated 'word' objects.

    We translate the whole sentence (best quality), then evenly distribute the
    resulting words across the source word timestamps. Word-by-word translation
    is grammatically broken; sentence translation distributed proportionally
    gives readable synced output.
    """
    if not words:
        return []
    source_text = " ".join(w["word"].strip() for w in words if w.get("word"))
    if not source_text.strip():
        return []
    translation = await llm_translate(source_text)
    if not translation.strip():
        return []
    tokens = [t for t in translation.split() if t]
    if not tokens:
        return []
    # Distribute tokens across source words proportionally.
    n_src = len(words)
    n_tok = len(tokens)
    out: list[dict[str, Any]] = []
    # Simple chunking: combine tokens so we end up with one entry per source word.
    # If we have more tokens than source words, group extras into the last words.
    if n_tok <= n_src:
        # Map each token to a source word, leaving some source words empty.
        # Spread tokens roughly evenly.
        step = n_src / n_tok
        used = [""] * n_src
        for i, tok in enumerate(tokens):
            idx = min(int(i * step), n_src - 1)
            used[idx] = (used[idx] + " " + tok).strip() if used[idx] else tok
        for src, tok in zip(words, used):
            out.append({"word": tok, "start": src["start"], "end": src["end"]})
    else:
        # More tokens than source words: bucket tokens to source words.
        step = n_tok / n_src
        cursor = 0.0
        for i, src in enumerate(words):
            next_cursor = (i + 1) * step
            bucket = tokens[int(cursor): int(next_cursor)] if i < n_src - 1 else tokens[int(cursor):]
            cursor = next_cursor
            out.append({"word": " ".join(bucket).strip(), "start": src["start"], "end": src["end"]})
    return out


def _post_to_mongo_doc(post: Post) -> dict[str, Any]:
    doc = post.model_dump(mode="python")
    doc["created_at"] = post.created_at.isoformat()
    return doc


def _mongo_doc_to_post(doc: dict[str, Any]) -> dict[str, Any]:
    doc.pop("_id", None)
    if isinstance(doc.get("created_at"), str):
        try:
            doc["created_at"] = datetime.fromisoformat(doc["created_at"])
        except Exception:  # noqa: BLE001
            doc["created_at"] = datetime.now(timezone.utc)
    return doc


# ---------------------------------------------------------------------------
# Web Push helpers
# ---------------------------------------------------------------------------
def _send_one_push_sync(
    subscription: Dict[str, Any], payload: Dict[str, Any]
) -> Tuple[Optional[int], Optional[str]]:
    """Synchronously send one web push.

    Returns a (status_code, reason_text) tuple:
      • (None, None)              on success.
      • (status_code, reason_text) when Apple/Mozilla/Google rejected the
        push — `reason_text` is the JSON `reason` field (e.g. "BadDeviceToken",
        "VapidPkHashMismatch") or the raw response body if not JSON.
      • (None, str(error))        for unexpected internal errors.
    """
    if VAPID_INSTANCE is None:
        logger.warning("push send skipped: VAPID key not loaded")
        return None, "vapid key not loaded"
    try:
        webpush(
            subscription_info=subscription,
            data=json.dumps(payload),
            vapid_private_key=VAPID_INSTANCE,
            vapid_claims={"sub": VAPID_CONTACT_EMAIL},
        )
        return None, None
    except WebPushException as exc:
        response = getattr(exc, "response", None)
        status = getattr(response, "status_code", None)
        # Try to decode Apple's structured response body for a precise reason.
        reason: Optional[str] = None
        if response is not None:
            try:
                body = response.json()
                reason = body.get("reason") or body.get("error") or json.dumps(body)
            except Exception:  # noqa: BLE001
                try:
                    reason = response.text[:200]
                except Exception:  # noqa: BLE001
                    reason = None
        if reason is None:
            reason = str(exc)
        logger.warning("push send failed (%s | %s): %s", status, reason, exc)
        return status, reason
    except Exception as exc:  # noqa: BLE001
        logger.warning("push send unexpected error: %s", exc)
        return None, str(exc)


async def send_push_to_others(post: Post) -> None:
    """Notify every subscribed device EXCEPT the sender of a brand-new post.

    Increments unread_count for each receiver and includes the new count in
    the payload so the service worker can call `navigator.setAppBadge(n)`.
    Notification format:
        title = "🖤"
        body  = "1 new message" / "N new messages" (uses recipient's unread
                count, NOT the post content — keeps the banner privacy-soft
                and lets users see "how many" at a glance).
    """
    if not VAPID_INSTANCE:
        return

    cursor = push_subs_col.find({"device_id": {"$ne": post.device_id}})
    receivers = await cursor.to_list(length=200)
    if not receivers:
        return

    for rec in receivers:
        try:
            new_count = int(rec.get("unread_count", 0)) + 1
        except (TypeError, ValueError):
            new_count = 1
        await push_subs_col.update_one(
            {"_id": rec["_id"]},
            {"$set": {"unread_count": new_count}},
        )
        body_line = (
            "1 new message" if new_count == 1 else f"{new_count} new messages"
        )
        # iOS PWA banner layout contract (works in concert with the dynamic
        # manifest swap on the frontend):
        #   • The TOP line ("from <app_name>") is iOS-rendered from the
        #     PWA manifest. Each recipient's PWA was installed against an
        #     identity-specific manifest, so the manifest name is already
        #     the SENDER's name on every recipient's phone. iOS handles
        #     that line for us.
        #   • The BOLD content line we control is `title` — we set it to
        #     the message-count phrase ("1 new message").
        #   • `body` is intentionally empty: the user explicitly asked
        #     for a TWO-line banner. iOS will not render a blank body
        #     row, so the result is sender-name-from-manifest + bold
        #     "N new messages" = two visible lines.
        # The legacy `author_name` is still kept in the payload so the
        # service worker can use it as a hard fallback if the client
        # somehow rendered the manifest without the dynamic name swap.
        author_line = (post.author_name or "").strip() or "new message"
        payload = {
            "title": body_line,
            "body": "",
            "author_name": author_line,
            "tag": "danya-rachel-post",
            "badge_count": new_count,
            "url": "/",
            "post_id": post.id,
        }
        # Run the synchronous pywebpush call off the event loop.
        status, _reason = await asyncio.to_thread(
            _send_one_push_sync, rec["subscription"], payload
        )
        # Prune dead subscriptions (404 = not found, 410 = gone/unsubscribed).
        # Apple/Mozilla/Google all use these codes to signal a permanently
        # dead push token. Keeping them around would just spam logs forever.
        if status in (404, 410):
            try:
                await push_subs_col.delete_one({"_id": rec["_id"]})
                logger.info("pruned dead push subscription for device %s", rec.get("device_id"))
            except Exception as exc:  # noqa: BLE001
                logger.warning("failed to prune dead subscription: %s", exc)


# ---------------------------------------------------------------------------
# FastAPI app
# ---------------------------------------------------------------------------
app = FastAPI(title="dayna ❤ rachel")
api = APIRouter(prefix="/api")


@api.get("/")
async def root() -> dict[str, str]:
    return {"message": "dayna ❤ rachel api online"}


@api.get("/posts", response_model=List[Post])
async def list_posts() -> list[Post]:
    cursor = posts_col.find({}, {"_id": 0})
    docs = await cursor.to_list(length=1000)
    docs.sort(key=lambda d: d.get("created_at", ""))
    return [Post(**_mongo_doc_to_post(d)) for d in docs]


@api.post("/posts", response_model=Post)
async def create_post(body: PostCreate, background: BackgroundTasks) -> Post:
    if not body.text and not body.media and not body.audio:
        raise HTTPException(status_code=400, detail="Empty post.")

    original_lang = detect_lang(body.text) if body.text.strip() else None
    # Translation is intentionally NOT awaited here — the LLM call can take
    # 5–30 s under load and frequently caused the front-end to show
    # "Could not send post" when an ingress/proxy timeout was hit before
    # the response made it back. We persist the post immediately with an
    # empty translation, then fill it in via a background task. The feed
    # poll (every 8 s) will pick up the translation a moment later.
    translated_lang = other_lang(original_lang) if original_lang else None

    # Determine post type
    if body.audio:
        post_type: PostType = "audio"
    elif body.media and body.text:
        post_type = "mixed"
    elif body.media:
        post_type = "image" if all(m.kind == "image" for m in body.media) else "video"
    else:
        post_type = "text"

    post = Post(
        device_id=body.device_id,
        type=post_type,
        text=body.text,
        translation="",  # filled in by translate_post_background
        original_lang=original_lang,
        translated_lang=translated_lang,
        media=body.media,
        audio=body.audio,
        author_name=(body.author_name or "").strip(),
    )
    await posts_col.insert_one(_post_to_mongo_doc(post))

    # Fire-and-forget translation (only for text-bearing posts; audio posts
    # already carry their own translation from /api/transcribe).
    if body.text.strip():
        background.add_task(translate_post_background, post.id, body.text)

    # Fire-and-forget push notification to every OTHER subscribed device.
    background.add_task(send_push_to_others, post)

    return post


async def translate_post_background(post_id: str, text: str) -> None:
    """Translate a post asynchronously and write the result back to Mongo.

    Called as a FastAPI BackgroundTask after the post has already been
    returned to the client. Any error here is logged but never propagated
    — the post stays in the feed without a translation.
    """
    try:
        translation = await llm_translate(text)
    except Exception as exc:  # noqa: BLE001
        logger.exception("background translate failed for %s: %s", post_id, exc)
        return
    if not translation:
        return
    try:
        await posts_col.update_one(
            {"id": post_id},
            {"$set": {"translation": translation}},
        )
    except Exception as exc:  # noqa: BLE001
        logger.exception("background translate db update failed for %s: %s", post_id, exc)


@api.post("/translate", response_model=TranslateResponse)
async def api_translate(body: TranslateRequest) -> TranslateResponse:
    if not body.text.strip():
        raise HTTPException(status_code=400, detail="Empty text.")
    src = detect_lang(body.text)
    tgt = other_lang(src)
    try:
        translation = await llm_translate(body.text)
    except Exception as exc:  # noqa: BLE001
        logger.exception("translate failed: %s", exc)
        raise HTTPException(status_code=502, detail="Translation upstream error.") from exc
    return TranslateResponse(
        original=body.text,
        translation=translation,
        original_lang=src,
        translated_lang=tgt,
    )


@api.post("/transcribe", response_model=TranscribeResponse)
async def api_transcribe(body: TranscribeRequest) -> TranscribeResponse:
    try:
        result = await whisper_transcribe(body.data_url, with_words=True)
    except Exception as exc:  # noqa: BLE001
        logger.exception("whisper failed: %s", exc)
        raise HTTPException(status_code=502, detail=f"Transcription failed: {exc}") from exc

    translation = ""
    translated_lang: Optional[str] = None
    translation_words: list[dict[str, Any]] = []
    if body.translate and result["text"]:
        try:
            translation = await llm_translate(result["text"])
            translated_lang = other_lang(result["language"] or detect_lang(result["text"]))
        except Exception as exc:  # noqa: BLE001
            logger.exception("translate after whisper failed: %s", exc)
        if result["words"]:
            try:
                translation_words = await translate_words(result["words"], translated_lang or "en")
            except Exception as exc:  # noqa: BLE001
                logger.exception("translate_words failed: %s", exc)

    return TranscribeResponse(
        text=result["text"],
        language=result["language"] or detect_lang(result["text"] or ""),
        duration=result["duration"],
        words=[WordTs(**w) for w in result["words"]],
        translation=translation,
        translated_lang=translated_lang,
        translation_words=[WordTs(**w) for w in translation_words],
    )


@api.post("/dictate")
async def api_dictate(body: DictateRequest) -> dict[str, Any]:
    try:
        result = await whisper_transcribe(body.data_url, with_words=False)
    except Exception as exc:  # noqa: BLE001
        logger.exception("dictation failed: %s", exc)
        raise HTTPException(status_code=502, detail=f"Dictation failed: {exc}") from exc
    return {"text": result["text"], "language": result["language"]}


# ---------------------------------------------------------------------------
# Push notifications API
# ---------------------------------------------------------------------------
@api.get("/push/vapid-public-key")
async def get_vapid_public_key() -> dict[str, str]:
    """Frontend needs this to call PushManager.subscribe().

    Returns the key DERIVED from VAPID_PRIVATE_KEY so it always matches the
    JWT signature the backend will produce. Falls back to the env var only
    if derivation failed (which would mean push is disabled anyway).
    """
    return {"key": DERIVED_VAPID_PUBLIC_KEY or VAPID_PUBLIC_KEY}


@api.post("/push/subscribe")
async def subscribe_push(body: PushSubscribeRequest) -> dict[str, Any]:
    """Store / update a device's PushSubscription + display name."""
    now_iso = datetime.now(timezone.utc).isoformat()
    await push_subs_col.update_one(
        {"device_id": body.device_id},
        {
            "$set": {
                "device_id": body.device_id,
                "subscription": body.subscription,
                "name": body.name.strip()[:40],
                "updated_at": now_iso,
            },
            "$setOnInsert": {
                "unread_count": 0,
                "created_at": now_iso,
            },
        },
        upsert=True,
    )
    return {"ok": True}


@api.post("/push/unsubscribe/{device_id}")
async def unsubscribe_push(device_id: str) -> dict[str, Any]:
    """Remove a device's subscription."""
    result = await push_subs_col.delete_one({"device_id": device_id})
    return {"ok": True, "removed": int(result.deleted_count)}


@api.post("/push/clear-badge/{device_id}")
async def clear_badge(device_id: str) -> dict[str, Any]:
    """Reset unread_count to 0 for a device (call when app is opened)."""
    await push_subs_col.update_one(
        {"device_id": device_id},
        {"$set": {"unread_count": 0}},
    )
    return {"ok": True}


@api.get("/push/unread/{device_id}")
async def get_unread(device_id: str) -> dict[str, int]:
    """Get the current unread count for a device."""
    doc = await push_subs_col.find_one({"device_id": device_id})
    count = int((doc or {}).get("unread_count", 0))
    return {"unread": count}


@api.post("/push/test/{device_id}")
async def push_test(device_id: str, as_identity: str = "") -> dict[str, Any]:
    """Fire a test push notification at a specific device immediately.

    Used by the "enable notifications" button so the user gets visible
    confirmation that the end-to-end push pipeline is wired up correctly
    on their phone. Returns the upstream status code (None / 200 / 400 /
    410 etc.) so the front-end can show a precise error if something
    went wrong.

    The test banner mirrors the new real-push layout (single bold
    content line; the sender name lives in the iOS app-name slot via
    the per-identity manifest):
        Top line     — iOS-rendered from manifest.name (the SENDER's
                       identity on the receiver's phone)
        Bold line    — "notifications enabled"
    That way the very first banner clearly confirms enablement rather
    than mimicking a real "1 new message" push. `force_show=true` is
    set so the service worker renders this banner even though the user
    is, by definition, inside the app when this fires.
    `as_identity` is preserved in the payload as `author_name` so the
    service worker can fall back to it if the manifest swap didn't
    happen yet on this device (e.g. PWA was installed before identity
    was picked).
    """
    if not VAPID_INSTANCE:
        return {"ok": False, "error": "vapid key not loaded on backend"}
    doc = await push_subs_col.find_one({"device_id": device_id})
    if not doc or not doc.get("subscription"):
        return {"ok": False, "error": "no subscription for this device"}

    # Compute the SENDER name (opposite identity) only as a fallback for
    # the SW — iOS rendering should pick up the manifest name as the
    # banner header.
    identity_clean = (as_identity or "").strip().lower()
    if identity_clean == "danya":
        author_line = "rachel"
    elif identity_clean == "rachel":
        author_line = "danya"
    else:
        author_line = "new message"

    payload = {
        "title": "notifications enabled",
        "body": "",
        "author_name": author_line,
        "tag": "danya-rachel-test",
        "badge_count": 0,
        "url": "/",
        # The test push fires immediately after the user taps the "enable
        # notifications" pill, which means they're definitely inside the
        # app at that moment. The SW would otherwise suppress in-app
        # banners — but this one MUST appear so the user gets visible
        # confirmation that push is wired up end-to-end. force_show=true
        # bypasses the in-app suppression for this single push.
        "force_show": True,
    }
    status, reason = await asyncio.to_thread(
        _send_one_push_sync, doc["subscription"], payload
    )
    if status is None and reason is None:
        return {"ok": True, "message": "test push delivered"}
    if status is None:
        return {"ok": False, "error": reason or "internal error"}
    return {
        "ok": False,
        "error": f"{reason}" if reason else f"push provider returned HTTP {status}",
        "status": status,
        "reason": reason,
    }


# ---------------------------------------------------------------------------
# One-shot admin wipe (TEMPORARY — remove after first prod wipe is done)
# Secret-token in the path makes this effectively unguessable. There is no
# authentication on this app, so we cannot use cookies/headers easily from a
# phone browser.  Hitting this URL once from any device clears all posts.
# ---------------------------------------------------------------------------
_WIPE_SECRET = "danya-loves-rachel-clean-slate-2026-xyz789"


@api.get("/admin/wipe/" + _WIPE_SECRET)
async def admin_wipe() -> dict[str, Any]:
    result = await posts_col.delete_many({})
    return {
        "ok": True,
        "deleted": int(result.deleted_count),
        "message": "all posts removed. clean slate ready 🖤",
    }


# ---------------------------------------------------------------------------
# One-shot surgical cleanup of agent debug posts left on production.
# Only deletes posts whose device_id is in a hard-coded junk list — these IDs
# can never match the real `dev_xxxxxxxx_xxxxxxxxxx` format used by the
# client, so this is safe to run against the live DB. Remove this endpoint
# after the user confirms cleanup is done.
# ---------------------------------------------------------------------------
_AGENT_TEST_DEVICE_IDS = [
    "debug-prod-text",
    "debug-text",
    "debug-img",
    "diag-1",
    "diag-2",
    "diag-3",
    "diag-4",
    "diag-5",
    "smoke-test-device-A",
    "smoke-test-device-B",
    "final-test-A",
    "final-test-B",
    "test-push-device-1",
    "test-push-device-2",
    "timing-test",
    "mixed-test",
    "img-only",
]


@api.get("/admin/cleanup-agent-tests/" + _WIPE_SECRET)
async def admin_cleanup_agent_tests() -> dict[str, Any]:
    """Remove ONLY posts authored by known agent-debug device IDs.

    Safe: never touches posts whose device_id starts with 'dev_' (the
    real client-side prefix).
    """
    result = await posts_col.delete_many({"device_id": {"$in": _AGENT_TEST_DEVICE_IDS}})
    return {
        "ok": True,
        "deleted": int(result.deleted_count),
        "matched_device_ids": _AGENT_TEST_DEVICE_IDS,
        "message": "agent test posts removed 🖤",
    }


# ---------------------------------------------------------------------------
# Per-post delete (no auth — same threat model as the rest of the app: the
# link is the secret). Useful for the user to nuke individual posts from
# their phone if needed.
# ---------------------------------------------------------------------------
@api.delete("/posts/{post_id}")
async def delete_post(post_id: str) -> dict[str, Any]:
    result = await posts_col.delete_one({"id": post_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Post not found.")
    return {"ok": True, "deleted": post_id}


# ---------------------------------------------------------------------------
# Wire app
# ---------------------------------------------------------------------------
app.include_router(api)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get("CORS_ORIGINS", "*").split(","),
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("shutdown")
async def shutdown_db_client() -> None:
    client.close()
