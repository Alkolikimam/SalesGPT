from pathlib import Path
from supertonic import TTS

OUTPUT_DIR = Path("../voice_output/fixed")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

tts = TTS(auto_download=True)
voice = tts.get_voice_style(voice_name="F2")

wav, _ = tts.synthesize(
    text="İyi günler dilerim.",
    voice_style=voice,
    lang="tr",
    total_steps=12,
    speed=1.0,
    silence_duration=0.25,
    verbose=False,
)

output = OUTPUT_DIR / "186_iyi_gunler.wav"
tts.save_audio(wav, str(output))

print("TAMAMLANDI:", output.resolve())