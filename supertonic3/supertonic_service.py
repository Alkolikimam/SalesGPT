from pathlib import Path
import hashlib
import re

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel
from supertonic import TTS


app = FastAPI(title="Hande Supertonic TTS")

BASE_DIR = Path(__file__).resolve().parent
PROJECT_DIR = BASE_DIR.parent

FIXED_DIR = PROJECT_DIR / "voice_output" / "fixed"
DYNAMIC_DIR = PROJECT_DIR / "voice_output" / "dynamic"

FIXED_DIR.mkdir(parents=True, exist_ok=True)
DYNAMIC_DIR.mkdir(parents=True, exist_ok=True)


print("Supertonic yukleniyor...")

tts = TTS(auto_download=True)
voice = tts.get_voice_style(voice_name="F2")

print("Hande F2 hazir.")


class TTSRequest(BaseModel):
    text: str


# ---------------------------------------------------------
# SABİT CÜMLELER
# ---------------------------------------------------------

FIXED_PHRASES = {
    "anlıyorum.": "040_anliyorum.wav",
    "anladım.": "041_anladim.wav",
    "anladım, tabii.": "042_anladim_tabii.wav",
    "tabii ki.": "043_tabii.wav",
    "elbette.": "044_elbette.wav",
    "peki.": "045_peki.wav",
    "tamamdır.": "046_tamamdir.wav",
    "teşekkür ederim.": "047_tesekkur.wav",
    "çok teşekkür ederim.": "048_cok_tesekkur.wav",
    "memnuniyetle.": "049_memnuniyetle.wav",
    "bir saniye lütfen.": "150_bir_saniye.wav",
    "hemen bakıyorum.": "151_hemen_bakiyorum.wav",
    "hemen kontrol ediyorum.": "152_kontrol_ediyorum.wav",
    "tekrar eder misiniz?": "141_tekrar.wav",
    "iyi günler dilerim.": "186_iyi_gunler.wav",
}


def normalize_text(text: str) -> str:
    """
    TTS öncesi temel normalizasyon.
    Finxpro'nun F2 tarafından daha doğal okunması gerekiyorsa
    ileride burada fonetik karşılık ekleyebiliriz.
    """
    text = text.strip()
    text = re.sub(r"\s+", " ", text)
    return text


def fixed_audio_for(text: str):
    key = normalize_text(text).lower()

    filename = FIXED_PHRASES.get(key)

    if not filename:
        return None

    path = FIXED_DIR / filename

    if not path.exists():
        return None

    return path


def dynamic_filename(text: str) -> Path:
    digest = hashlib.sha256(text.encode("utf-8")).hexdigest()[:20]
    return DYNAMIC_DIR / f"{digest}.wav"


@app.get("/health")
def health():
    return {
        "status": "ok",
        "voice": "F2",
        "language": "tr",
        "steps": 12,
        "speed": 1.0,
    }


@app.post("/tts")
def synthesize(req: TTSRequest):

    text = normalize_text(req.text)

    if not text:
        raise HTTPException(status_code=400, detail="Bos metin.")

    # 1. Önceden üretilmiş WAV var mı?
    fixed = fixed_audio_for(text)

    if fixed:
        return FileResponse(
            path=fixed,
            media_type="audio/wav",
            filename=fixed.name,
            headers={"X-TTS-Source": "fixed"},
        )

    # 2. Aynı dinamik cümle daha önce üretildi mi?
    output = dynamic_filename(text)

    if output.exists():
        return FileResponse(
            path=output,
            media_type="audio/wav",
            filename=output.name,
            headers={"X-TTS-Source": "cache"},
        )

    # 3. Yeni dinamik TTS üret
    wav, _ = tts.synthesize(
        text=text,
        voice_style=voice,
        lang="tr",
        total_steps=12,
        speed=1.0,
        silence_duration=0.25,
        verbose=False,
    )

    tts.save_audio(wav, str(output))

    return FileResponse(
        path=output,
        media_type="audio/wav",
        filename=output.name,
        headers={"X-TTS-Source": "dynamic"},
    )