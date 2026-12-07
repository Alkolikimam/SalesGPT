import os
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI


load_dotenv()

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
STT_MODEL = os.getenv("STT_MODEL", "gpt-4o-mini-transcribe")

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
    if not OPENAI_API_KEY:
        raise RuntimeError(
            "OPENAI_API_KEY .env icinde bulunamadi."
        )

    client = OpenAI(api_key=OPENAI_API_KEY)

    print("Model:", STT_MODEL)
    print("Dosya:", path)
    print()
    print("OpenAI STT basliyor...")

    with path.open("rb") as audio_file:
        result = client.audio.transcriptions.create(
            model=STT_MODEL,
            file=audio_file,
            language="tr",
        )

    return result.text.strip()


def main():
    wav_path = find_latest_wav()

    text = transcribe(wav_path)

    print()
    print("==============================")
    print("MUSTERI SOYLEDI")
    print("==============================")
    print()
    print(text)
    print()


if __name__ == "__main__":
    main()