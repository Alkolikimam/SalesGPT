from supertonic import TTS
import time

tts = TTS(auto_download=True)

text = (
    "Merhabalar, ben Hande. "
    "Finxpro'dan size ulaşıyorum. "
    "Finansal piyasalarla ilgili kısaca görüşmek istemiştim, nasılsınız?"
)

voice = tts.get_voice_style(voice_name="F1")

print("Sarah / F1 sesi üretiliyor...")

start = time.perf_counter()

wav, _ = tts.synthesize(
    text=text,
    voice_style=voice,
    lang="tr",
    total_steps=12,
    speed=1.0,
    silence_duration=0.25,
    verbose=False,
)

elapsed = time.perf_counter() - start

tts.save_audio(wav, "hande_sarah_12steps.wav")

print("TAMAMLANDI")
print("Üretim süresi:", round(elapsed, 2), "saniye")
print("Dosya: hande_sarah_12steps.wav")