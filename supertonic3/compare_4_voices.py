from supertonic import TTS

tts = TTS(auto_download=True)

text = (
    "Merhabalar, ben Hande. "
    "Finxpro'dan size ulaşıyorum. "
    "Finansal piyasalarla ilgili kısaca görüşmek istemiştim, nasılsınız?"
)

voices = ["F1", "F2", "F3", "F5"]

for voice_name in voices:
    print(f"{voice_name} üretiliyor...")

    voice = tts.get_voice_style(voice_name=voice_name)

    wav, _ = tts.synthesize(
        text=text,
        voice_style=voice,
        lang="tr",
        total_steps=12,
        speed=1.0,
        silence_duration=0.25,
        verbose=False,
    )

    output = f"hande_compare_{voice_name}.wav"
    tts.save_audio(wav, output)

    print(f"Tamamlandı: {output}")

print("Tüm sesler hazır.")