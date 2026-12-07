"""Ses koprusu: ses -> STT -> /chat -> Supertonic TTS."""

import asyncio
import base64
import io
import json
import os
import wave
from audioop import ulaw2lin
from pathlib import Path

import httpx
import websockets
from dotenv import load_dotenv

load_dotenv()

# ---------------------------------------------------------
# AYARLAR
# ---------------------------------------------------------

GROQ_API_KEY = os.getenv("GROQ_API_KEY")

STT_URL = "https://api.groq.com/openai/v1/audio/transcriptions"
STT_MODEL = os.getenv("STT_MODEL", "whisper-large-v3")

CHAT_URL = os.getenv(
    "CHAT_URL",
    "http://127.0.0.1:8000/chat",
)

TTS_URL = os.getenv(
    "TTS_URL",
    "http://127.0.0.1:8765/tts",
)

BASE_DIR = Path(__file__).resolve().parent
VOICE_OUTPUT_DIR = BASE_DIR / "voice_output"
VOICE_OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


# ---------------------------------------------------------
# STT
# ---------------------------------------------------------

def transcribe(audio_bytes: bytes, audio_format: str = "wav") -> str:
    if not GROQ_API_KEY:
        raise RuntimeError("GROQ_API_KEY not configured")

    files = {
        "file": (
            f"utterance.{audio_format}",
            audio_bytes,
        )
    }

    data = {
        "model": STT_MODEL,
        "language": "tr",
    }

    response = httpx.post(
        STT_URL,
        headers={
            "Authorization": f"Bearer {GROQ_API_KEY}"
        },
        files=files,
        data=data,
        timeout=60,
    )

    response.raise_for_status()

    text = response.json()["text"].strip()

    print(f"[STT] {text}")

    return text


# ---------------------------------------------------------
# SALESGPT / CHAT
# ---------------------------------------------------------

async def chat(
    session_id: str,
    human_say: str,
    client: httpx.AsyncClient | None = None,
) -> str:

    own_client = client is None

    client = client or httpx.AsyncClient(timeout=120)

    try:
        response = await client.post(
            CHAT_URL,
            json={
                "session_id": session_id,
                "human_say": human_say,
            },
        )

        response.raise_for_status()

        data = response.json()

        reply = data.get("response", "").strip()

        print(f"[AI] {reply}")

        return reply

    finally:
        if own_client:
            await client.aclose()


# ---------------------------------------------------------
# KONTROL TOKENLARI
# ---------------------------------------------------------

def extract_control_tokens(text: str) -> tuple[str, dict]:
    flags = {
        "transfer": "<TRANSFER_TO_HUMAN>" in text,
        "end_turn": "<END_OF_TURN>" in text,
        "end_call": "<END_OF_CALL>" in text,
    }

    clean_text = (
        text
        .replace("<TRANSFER_TO_HUMAN>", "")
        .replace("<END_OF_TURN>", "")
        .replace("<END_OF_CALL>", "")
        .strip()
    )

    return clean_text, flags


# ---------------------------------------------------------
# SUPERTONIC F2
# ---------------------------------------------------------

async def synthesize(text: str) -> bytes:
    """
    Supertonic servisinden WAV alir.

    Servis:
    http://127.0.0.1:8765/tts

    Sabit bir cumle mevcutsa servis hazir WAV'i verir.
    Yoksa Supertonic F2 ile dinamik WAV uretir.
    """

    clean_text, _ = extract_control_tokens(text)

    if not clean_text:
        return b""

    async with httpx.AsyncClient(timeout=120) as client:

        response = await client.post(
            TTS_URL,
            json={
                "text": clean_text
            },
        )

        response.raise_for_status()

        source = response.headers.get(
            "X-TTS-Source",
            "unknown",
        )

        print(f"[TTS] source={source}")

        return response.content


# ---------------------------------------------------------
# STT -> CHAT -> TTS
# ---------------------------------------------------------

async def handle_utterance(
    session_id: str,
    audio_bytes: bytes,
    audio_format: str = "wav",
) -> tuple[str, bytes]:

    text = transcribe(
        audio_bytes,
        audio_format,
    )

    if not text:
        return "", b""

    reply = await chat(
        session_id,
        text,
    )

    clean_reply, _ = extract_control_tokens(reply)

    tts_audio = await synthesize(clean_reply)

    return clean_reply, tts_audio


# ---------------------------------------------------------
# MULAW -> WAV
# ---------------------------------------------------------

def mulaw_to_wav(audio: bytes) -> bytes:
    """
    8 kHz mu-law sesini
    16-bit PCM WAV formatina cevirir.
    """

    buf = io.BytesIO()

    with wave.open(buf, "wb") as wav_file:
        wav_file.setnchannels(1)
        wav_file.setsampwidth(2)
        wav_file.setframerate(8000)
        wav_file.writeframes(
            ulaw2lin(audio, 2)
        )

    return buf.getvalue()


# ---------------------------------------------------------
# MEDIA NORMALIZATION
# ---------------------------------------------------------

def normalize_media(
    event: dict,
) -> tuple[str, str] | None:

    if event.get("event") != "media":
        return None

    media = event.get("media", {})

    payload = media.get("payload")

    if not payload:
        return None

    track = media.get(
        "track",
        "inbound",
    )

    return track, payload


# ---------------------------------------------------------
# AUDIO DOSYASI KAYDETME
# ---------------------------------------------------------

def save_audio(
    filename: str,
    audio_bytes: bytes,
) -> Path:

    output = VOICE_OUTPUT_DIR / filename

    output.write_bytes(audio_bytes)

    return output


# ---------------------------------------------------------
# PROVIDER AUDIO PLAYBACK
# ---------------------------------------------------------

async def play_audio(
    call_id: str,
    tts_audio: bytes,
) -> None:

    """
    BURASI bir sonraki adimda
    FreeSWITCH ESL ile doldurulacak.

    Su anda sadece WAV'i kaydeder.
    """

    if not tts_audio:
        return

    safe_call_id = (
        call_id
        .replace("/", "_")
        .replace("\\", "_")
        .replace(":", "_")
    )

    output = save_audio(
        f"call_{safe_call_id}.wav",
        tts_audio,
    )

    print(
        f"[AUDIO] Kaydedildi: {output}"
    )


# ---------------------------------------------------------
# STREAM
# ---------------------------------------------------------

async def run_stream(
    ws_url: str,
    session_id: str,
    *,
    chunk_ms: int = 2000,
) -> None:

    """
    Gelen telefon sesini:

    media
      ->
    mu-law
      ->
    WAV
      ->
    STT
      ->
    SalesGPT
      ->
    Supertonic
      ->
    play_audio

    akisindan gecirir.
    """

    buffer = bytearray()

    chunk_bytes = (
        8000
        * max(
            1,
            chunk_ms // 1000,
        )
    )

    async with websockets.connect(
        ws_url
    ) as ws:

        async for raw in ws:

            event = json.loads(raw)

            frame = normalize_media(
                event
            )

            if frame is None:
                continue

            track, payload = frame

            if track != "inbound":
                continue

            buffer += base64.b64decode(
                payload
            )

            if len(buffer) < chunk_bytes:
                continue

            wav_audio = mulaw_to_wav(
                bytes(buffer)
            )

            buffer.clear()

            text = transcribe(
                wav_audio,
                "wav",
            )

            if not text:
                continue

            reply = await chat(
                session_id,
                text,
            )

            clean_reply, flags = (
                extract_control_tokens(
                    reply
                )
            )

            if clean_reply:

                tts_audio = await synthesize(
                    clean_reply
                )

                await play_audio(
                    session_id,
                    tts_audio,
                )

            if flags["transfer"]:
                print(
                    "[CALL] Human transfer requested."
                )

            if flags["end_call"]:
                print(
                    "[CALL] End call requested."
                )
                break


# ---------------------------------------------------------
# SADECE TTS TESTI
# ---------------------------------------------------------

async def test_tts() -> None:

    text = (
        "Finansal piyasaları aktif takip ediyor musunuz, "
        "yoksa daha çok zaman zaman göz atan tarafta mısınız?"
    )

    print()
    print("Supertonic TTS testi basliyor...")

    audio = await synthesize(text)

    if not audio:
        raise RuntimeError(
            "TTS bos audio dondurdu."
        )

    output = save_audio(
        "bridge_dynamic_test.wav",
        audio,
    )

    print()
    print("TTS TEST BASARILI")
    print(f"Boyut: {len(audio)} byte")
    print(f"Dosya: {output}")


# ---------------------------------------------------------
# TEMEL TESTLER
# ---------------------------------------------------------

def basic_tests() -> None:

    wav_audio = mulaw_to_wav(
        b"\xff" * 8000
    )

    assert (
        wav_audio[:4] == b"RIFF"
        and wav_audio[8:12] == b"WAVE"
    ), "mulaw -> WAV bozuk"

    media_test = normalize_media(
        {
            "event": "media",
            "media": {
                "track": "inbound",
                "payload": "AA==",
            },
        }
    )

    assert media_test == (
        "inbound",
        "AA==",
    )

    assert (
        normalize_media(
            {"event": "stop"}
        )
        is None
    )

    print(
        "OK: basic audio tests"
    )


# ---------------------------------------------------------
# MAIN
# ---------------------------------------------------------

async def main() -> None:

    basic_tests()

    await test_tts()


if __name__ == "__main__":
    asyncio.run(main())