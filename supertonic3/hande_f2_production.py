from supertonic import TTS

tts = TTS(auto_download=True)

text = (
    "Merhabalar, ben Hande. "
    "Finxpro'dan size ulaşıyorum. "
    "Finansal piyasalarla ilgili kısaca görüşmek istemiştim, nasılsınız?"
)

voice = tts.get_voice_style(voice_name="F2")

wav, _ = tts.synthesize(
    text=text,
    voice_style=voice,
    lang="tr",
    total_steps=12,
    speed=1.0,
    silence_duration=0.25,
    verbose=False,
)

tts.save_audio(wav, "hande_f2_production.wav")

print("TAMAMLANDI: hande_f2_production.wav")