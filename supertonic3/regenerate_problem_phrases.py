from pathlib import Path
from supertonic import TTS

OUTPUT_DIR = Path("../voice_output/fixed")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

tts = TTS(auto_download=True)
voice = tts.get_voice_style(voice_name="F2")

phrases = {
    "080_ilgilenmiyorum_ilk.wav": (
        "Anlıyorum. Zaten sizden şu anda herhangi bir işlem yapmanızı istemiyorum. "
        "Sadece konuyu kısaca aktarayım. "
        "Sonrasında sizin için uygun olup olmadığına siz karar verirsiniz."
    ),

    "184_geri_donus.wav": (
        "Finansal piyasalar hakkında daha detaylı bilgi almak isterseniz, "
        "bu numaradan bize geri dönüş sağlayabilirsiniz. "
        "Dilerseniz yatırım uzmanımızla da görüşebilirsiniz."
    ),

    "185_kapanis_full.wav": (
        "Finansal piyasalar hakkında daha detaylı bilgi almak isterseniz, "
        "bu numaradan bize geri dönüş sağlayabilirsiniz. "
        "Dilerseniz yatırım uzmanımızla da görüşebilirsiniz. "
        "Vaktinizi ayırdığınız için teşekkür ederim. "
        "İyi günler dilerim."
    ),
}

for filename, text in phrases.items():
    print("Üretiliyor:", filename)

    wav, _ = tts.synthesize(
        text=text,
        voice_style=voice,
        lang="tr",
        total_steps=12,
        speed=1.0,
        silence_duration=0.25,
        verbose=False,
    )

    output = OUTPUT_DIR / filename
    tts.save_audio(wav, str(output))

    print("TAMAM:", output)

print("3 dosya yeniden üretildi.")