from supertonic import TTS

tts = TTS(auto_download=True)

text = (
    "Merhabalar, ben Hande. "
    "Finxpro'dan size ulaşıyorum. "
    "Finansal piyasalarla ilgili kısaca görüşmek istemiştim, nasılsınız?"
)

for voice in ["F1", "F2", "F3", "F4", "F5"]:
    print(f"{voice} üretiliyor...")

    style = tts.get_voice_style(voice_name=voice)

    wav, duration = tts.synthesize(
        text=text,
        voice_style=style,
        lang="tr",
        total_steps=10,
        speed=1.0,
        silence_duration=0.25,
        verbose=False,
    )

    output = f"hande_{voice}.wav"
    tts.save_audio(wav, output)

    print(f"{output} tamamlandı")

print("TÜM SESLER HAZIR")