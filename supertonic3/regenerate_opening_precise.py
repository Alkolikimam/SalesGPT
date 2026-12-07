from pathlib import Path
import numpy as np
from supertonic import TTS

OUTPUT_DIR = Path("../voice_output/fixed")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

SAMPLE_RATE = 24000
PAUSE_MS = 55

tts = TTS(auto_download=True)
voice = tts.get_voice_style(voice_name="F2")


def trim_silence(audio, threshold=0.002):
    audio = np.asarray(audio).squeeze()

    indexes = np.where(np.abs(audio) > threshold)[0]

    if len(indexes) == 0:
        return audio

    return audio[indexes[0]:indexes[-1] + 1]


part1 = (
    "Merhabalar, ben Hande. "
    "Finxpro'dan size ulaşıyorum. "
    "Piyasalarla ilgili kısaca görüşmek istemiştim"
)

part2 = "Nasılsınız?"

wav1, _ = tts.synthesize(
    text=part1,
    voice_style=voice,
    lang="tr",
    total_steps=12,
    speed=1.0,
    silence_duration=0.0,
    verbose=False,
)

wav2, _ = tts.synthesize(
    text=part2,
    voice_style=voice,
    lang="tr",
    total_steps=12,
    speed=1.0,
    silence_duration=0.0,
    verbose=False,
)

wav1 = trim_silence(wav1)
wav2 = trim_silence(wav2)

pause = np.zeros(
    int(SAMPLE_RATE * PAUSE_MS / 1000),
    dtype=wav1.dtype
)

combined = np.concatenate([
    wav1,
    pause,
    wav2
])

output = OUTPUT_DIR / "001_opening.wav"
tts.save_audio(combined, str(output))

print("OPENING HAZIR:", output.resolve())
print(f"Kontrollu ara: {PAUSE_MS} ms")