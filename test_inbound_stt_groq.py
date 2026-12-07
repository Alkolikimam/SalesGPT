import os
from pathlib import Path

import httpx
from dotenv import load_dotenv


load_dotenv()

GROQ_API_KEY = os.getenv("GROQ_API_KEY")
STT_MODEL = os.getenv("STT_MODEL", "whisper-large-v3")

STT_URL = "https://api.groq.com/openai/v1/audio/transcriptions"

PROJECT_DIR = Path(__file__).resolve().parent
INBOUND_DIR = PROJECT_DIR / "voice_output" / "inbound"


def find_latest_wav() -> Path:
    wav_files = list(INBOUND_DIR.glob("*.wav"))

    if not wav_files:
        raise RuntimeError(
            f"WAV bulunamadi: {INBOUND_DIR}"
        )

    return max(
        wav_files,
        key=lambda path: path.stat().st_mtime
    )


def transcribe(path: Path) -> str:
    if not GROQ_API_KEY:
        raise RuntimeError(
            "GROQ_API_KEY .env icinde bulunamadi."
        )

    print("Model:", STT_MODEL)
    print("Dosya:", path)
    print()
    print("Groq STT basliyor...")

    with path.open("rb") as audio_file:

        files = {
            "file": (
                path.name,
                audio_file,
                "audio/wav",
            )
        }

        data = {
            "model": STT_MODEL,
            "language": "tr",
            "response_format": "json",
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

    return response.json()["text"].strip()


def main():
    wav_path = find_latest_wav()

    text = transcribe(wav_path)

    print()
    print("==============================")
    print("GROQ - MUSTERI SOYLEDI")
    print("==============================")
    print()
    print(text)
    print()


if __name__ == "__main__":
    main()