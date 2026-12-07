from pathlib import Path
from supertonic import TTS

# ============================================================
# HANDE / FINXPRO - SABIT SES KUTUPHANESI
# Supertonic 3
# Voice: F2
# Language: Turkish
# Steps: 12
# Speed: 1.0
# ============================================================

OUTPUT_DIR = Path("../voice_output/fixed")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

tts = TTS(auto_download=True)
voice = tts.get_voice_style(voice_name="F2")

phrases = [

    # --------------------------------------------------------
    # AÇILIŞ
    # --------------------------------------------------------

    (
        "001_opening.wav",
        "Merhabalar, ben Hande. Finxpro'dan size ulaşıyorum. "
        "Finansal piyasalarla ilgili çok kısa bir bilgi paylaşacağım."
    ),

    (
        "002_kisa_tanitim.wav",
        "Sizi uzun tutmayacağım, önce neden aradığımı kısaca aktarayım."
    ),

    (
        "003_kisa_aciklama.wav",
        "Size sadece birkaç cümleyle konuyu anlatayım."
    ),

    (
        "004_karar_yok.wav",
        "Şu anda herhangi bir karar vermenizi istemiyorum, "
        "önce konuyu kısaca aktarayım."
    ),

    # --------------------------------------------------------
    # PROFIL / İLGİ ALANI
    # --------------------------------------------------------

    (
        "010_piyasa_takibi.wav",
        "Finansal piyasaları aktif takip ediyor musunuz, "
        "yoksa daha çok zaman zaman göz atan tarafta mısınız?"
    ),

    (
        "011_doviz_altin_abd.wav",
        "Daha çok döviz ve forex tarafını mı takip ediyorsunuz, "
        "yoksa altın ve ABD hisseleri mi ilginizi çekiyor?"
    ),

    (
        "012_deneyim.wav",
        "Daha önce piyasalarda işlem yaptınız mı, "
        "yoksa daha çok takip eden tarafta mısınız?"
    ),

    (
        "013_kendi_uzman.wav",
        "Bu piyasaları genelde kendiniz mi takip ediyorsunuz, "
        "yoksa uzman görüşlerinden de faydalanıyor musunuz?"
    ),

    (
        "014_kisa_uzun_vade.wav",
        "Daha çok kısa vadeli piyasa hareketleri mi ilginizi çekiyor, "
        "yoksa uzun vadeli değerlendirmeler mi?"
    ),

    (
        "015_hangi_piyasa.wav",
        "En çok hangi piyasayı takip ediyorsunuz; "
        "döviz, altın, hisseler, endeksler veya farklı bir alan mı?"
    ),

    (
        "016_haber_takibi.wav",
        "Piyasa haberlerini düzenli takip ediyor musunuz, "
        "yoksa önemli gelişmeler olduğunda mı bakıyorsunuz?"
    ),

    # --------------------------------------------------------
    # DENEYİMLİ MÜŞTERİ
    # --------------------------------------------------------

    (
        "020_deneyimli_anladim.wav",
        "Anladım, o zaman temel konularla vaktinizi almayayım."
    ),

    (
        "021_deneyimli_devam.wav",
        "Bu durumda doğrudan sizin için daha ilgili olan kısma geçelim."
    ),

    (
        "022_hangi_arac.wav",
        "Genellikle hangi piyasalarda işlem yapıyorsunuz?"
    ),

    (
        "023_aktif_pasif.wav",
        "Şu anda aktif olarak işlem yapıyor musunuz, "
        "yoksa piyasayı izlediğiniz bir dönemde misiniz?"
    ),

    # --------------------------------------------------------
    # DENEYİMSİZ MÜŞTERİ
    # --------------------------------------------------------

    (
        "030_deneyimsiz.wav",
        "Hiç sorun değil, çok temel ve kısa şekilde anlatabilirim."
    ),

    (
        "031_basit_aciklama.wav",
        "Karmaşık detaylara girmeden genel mantığı birkaç cümleyle açıklayayım."
    ),

    (
        "032_once_bilgi.wav",
        "Önce sadece bilgi edinmeniz yeterli. "
        "Sonrasında sizin için anlamlı olup olmadığına kendiniz karar verebilirsiniz."
    ),

    # --------------------------------------------------------
    # DOĞAL KISA TEPKİLER
    # --------------------------------------------------------

    ("040_anliyorum.wav", "Anlıyorum."),

    ("041_anladim.wav", "Anladım."),

    ("042_anladim_tabii.wav", "Anladım, tabii."),

    ("043_tabii.wav", "Tabii ki."),

    ("044_elbette.wav", "Elbette."),

    ("045_peki.wav", "Peki."),

    ("046_tamamdir.wav", "Tamamdır."),

    ("047_tesekkur.wav", "Teşekkür ederim."),

    ("048_cok_tesekkur.wav", "Çok teşekkür ederim."),

    ("049_memnuniyetle.wav", "Memnuniyetle."),

    # --------------------------------------------------------
    # KONUŞMAYI İLERLETME
    # --------------------------------------------------------

    (
        "050_kisaca_aciklayayim.wav",
        "Tabii, kısaca açıklayayım."
    ),

    (
        "051_bilgi_vereyim.wav",
        "İsterseniz size kısaca bilgi vereyim."
    ),

    (
        "052_detaylandirayim.wav",
        "İsterseniz bu kısmı biraz daha detaylandırabilirim."
    ),

    (
        "053_devam_edeyim.wav",
        "Buradan kısaca devam edeyim."
    ),

    (
        "054_sorabilirsiniz.wav",
        "Aklınıza takılan bir nokta varsa sorabilirsiniz."
    ),

    (
        "055_baska_sorunuz.wav",
        "Başka merak ettiğiniz bir konu var mı?"
    ),

    (
        "056_once_onu_aciklayayim.wav",
        "Tabii, öncelikle onu açıklayayım."
    ),

    # --------------------------------------------------------
    # NE HAKKINDA / KİMSİNİZ
    # --------------------------------------------------------

    (
        "060_ne_hakkinda.wav",
        "Finansal piyasalar ve piyasalardaki gelişmeler hakkında "
        "kısa bir bilgilendirme için arıyorum."
    ),

    (
        "061_ne_satiyorsunuz.wav",
        "Doğrudan bir ürün satmak için aramıyorum. "
        "Finansal piyasalar ve sunduğumuz hizmetler hakkında bilgi paylaşmak için ulaşıyorum."
    ),

    (
        "062_nereden_ariyorsunuz.wav",
        "Finxpro'dan arıyorum."
    ),

    (
        "063_siz_kimsiniz.wav",
        "Ben Hande, Finxpro'dan arıyorum."
    ),

    # --------------------------------------------------------
    # İLGİ OLUŞTUĞUNDA
    # --------------------------------------------------------

    (
        "070_ilgi_var.wav",
        "Anladım, o zaman sizin için ilgili olan kısmı biraz daha açayım."
    ),

    (
        "071_detayli_bilgi.wav",
        "Tabii, size bu konuda daha detaylı bilgi verebilirim."
    ),

    (
        "072_uzman.wav",
        "Bu konuda yatırım uzmanımız size daha detaylı yardımcı olabilir."
    ),

    (
        "073_uzmana_aktarim.wav",
        "İsterseniz sizi yatırım uzmanımıza aktarabilirim."
    ),

    (
        "074_aktarim.wav",
        "Tabii, bir saniye lütfen. Sizi yatırım uzmanımıza aktarıyorum."
    ),

    (
        "075_hatta_kalin.wav",
        "Lütfen hatta kalın, sizi bağlıyorum."
    ),

    # --------------------------------------------------------
    # İLGİLENMİYORUM
    # --------------------------------------------------------

    (
        "080_ilgilenmiyorum_ilk.wav",
        "Anlıyorum. Zaten şu anda herhangi bir işlem yapmanızı istemiyorum. "
        "Yalnızca konuyu çok kısa aktarayım, "
        "sonrasında sizin için anlamlı olup olmadığına siz karar verirsiniz."
    ),

    (
        "081_ilgilenmiyorum_kisa.wav",
        "Anlıyorum. O zaman yalnızca konunun ne olduğunu birkaç cümleyle söyleyeyim."
    ),

    (
        "082_ilgilenmiyorum_ikinci.wav",
        "Tabii, anladım. Sizi daha fazla meşgul etmeyeyim. "
        "İyi günler dilerim."
    ),

    # --------------------------------------------------------
    # VAKTİM YOK / MÜSAİT DEĞİLİM
    # --------------------------------------------------------

    (
        "090_vaktim_yok.wav",
        "Anlıyorum, sizi şu anda tutmayayım."
    ),

    (
        "091_ne_zaman_musait.wav",
        "Ne zaman görüşmek için müsait olursunuz?"
    ),

    (
        "092_zaman_teyit.wav",
        "Tabii, belirttiğiniz zamanda tekrar ulaşabiliriz."
    ),

    (
        "093_musait_degil_kapanis.wav",
        "Anlıyorum. O zaman vaktinizi almayayım, iyi günler dilerim."
    ),

    # --------------------------------------------------------
    # DAHA ÖNCE ZARAR ETTİM
    # --------------------------------------------------------

    (
        "100_zarar_anliyorum.wav",
        "Anlıyorum. Daha önce olumsuz bir deneyim yaşadıysanız "
        "temkinli yaklaşmanız çok doğal."
    ),

    (
        "101_zarar_vaat_yok.wav",
        "Benim amacım size kazanç sözü vermek değil. "
        "Yalnızca nasıl çalıştığımızı ve sunduğumuz bilgileri açıklamak."
    ),

    (
        "102_zarar_bilgi.wav",
        "İsterseniz herhangi bir işlem konuşmadan yalnızca genel bilgi üzerinden ilerleyebiliriz."
    ),

    (
        "103_karar_size_ait.wav",
        "Sonrasında değerlendirip değerlendirmemek tamamen size ait."
    ),

    # --------------------------------------------------------
    # GÜVEN / ŞÜPHE
    # --------------------------------------------------------

    (
        "110_guven.wav",
        "Temkinli yaklaşmanızı anlıyorum. "
        "Özellikle finansal konularda önce bilgi edinmek önemli."
    ),

    (
        "111_zorunluluk_yok.wav",
        "Herhangi bir işlem yapma zorunluluğunuz bulunmuyor."
    ),

    (
        "112_once_bilgi.wav",
        "Önce yalnızca bilgi alabilirsiniz, sonrasında kendiniz değerlendirebilirsiniz."
    ),

    (
        "113_soru.wav",
        "Dilerseniz aklınızdaki soruları önce bana yöneltebilirsiniz."
    ),

    # --------------------------------------------------------
    # RİSK / COMPLIANCE
    # --------------------------------------------------------

    (
        "120_risk.wav",
        "Finansal piyasalardaki işlemler risk içerir."
    ),

    (
        "121_garanti_yok.wav",
        "Finansal piyasalarda garanti edilmiş bir kazançtan söz etmek doğru olmaz."
    ),

    (
        "122_genel_bilgi.wav",
        "Paylaştığım bilgiler genel bilgilendirme amaçlıdır."
    ),

    (
        "123_karar.wav",
        "Değerlendirme ve karar tamamen size aittir."
    ),

    (
        "124_risk_getiri.wav",
        "Potansiyel getiri değerlendirilirken risk tarafını da birlikte ele almak gerekir."
    ),

    # --------------------------------------------------------
    # DETAYLI SORU
    # --------------------------------------------------------

    (
        "130_hangi_kisim.wav",
        "Tabii, hangi kısmı merak ettiğinizi söylerseniz oradan devam edelim."
    ),

    (
        "131_forex_genel.wav",
        "Forex tarafını mı merak ediyorsunuz, "
        "yoksa genel piyasa hizmetlerinden mi başlayalım?"
    ),

    (
        "132_teknik_soru.wav",
        "Bu daha teknik bir konu. "
        "Yanlış bilgi vermemek için sizi uzmanımıza yönlendirmem daha doğru olur."
    ),

    (
        "133_guncel_bilgi.wav",
        "Bu konuda size yanlış bilgi vermek istemem. "
        "Güncel bilgiyi yatırım uzmanımızdan teyit edebiliriz."
    ),

    # --------------------------------------------------------
    # SES / ANLAMA PROBLEMİ
    # --------------------------------------------------------

    (
        "140_duyamadim.wav",
        "Affedersiniz, son söylediğinizi tam duyamadım."
    ),

    (
        "141_tekrar.wav",
        "Tekrar eder misiniz?"
    ),

    (
        "142_ses_kesildi.wav",
        "Sesiniz kısa bir an kesildi, tekrar edebilir misiniz?"
    ),

    (
        "143_anlayamadim.wav",
        "Affedersiniz, söylediğinizi tam anlayamadım."
    ),

    # --------------------------------------------------------
    # GECİKME / BEKLETME
    # --------------------------------------------------------

    (
        "150_bir_saniye.wav",
        "Bir saniye lütfen."
    ),

    (
        "151_hemen_bakiyorum.wav",
        "Hemen bakıyorum."
    ),

    (
        "152_kontrol_ediyorum.wav",
        "Hemen kontrol ediyorum."
    ),

    (
        "153_tabii_bir_saniye.wav",
        "Tabii, bir saniye lütfen."
    ),

    # --------------------------------------------------------
    # YANLIŞ KİŞİ / NUMARA
    # --------------------------------------------------------

    (
        "160_yanlis_kisi.wav",
        "Anladım, kusura bakmayın."
    ),

    (
        "161_yanlis_numara.wav",
        "Anladım. Rahatsız ettiysem özür dilerim, iyi günler."
    ),

    # --------------------------------------------------------
    # BİR DAHA ARAMAYIN
    # --------------------------------------------------------

    (
        "170_aramayin.wav",
        "Elbette, talebinizi anladım. İyi günler dilerim."
    ),

    (
        "171_rahatsiz_etmeyecegim.wav",
        "Tabii, anladım. Sizi daha fazla rahatsız etmeyeceğim. İyi günler."
    ),

    # --------------------------------------------------------
    # KAPANIŞ
    # --------------------------------------------------------

    (
        "180_tesekkur_iyi_gunler.wav",
        "Teşekkür ederim, iyi günler dilerim."
    ),

    (
        "181_vakit_tesekkur.wav",
        "Vaktinizi ayırdığınız için teşekkür ederim."
    ),

    (
        "182_gorusmek_uzere.wav",
        "Teşekkür ederim, görüşmek üzere."
    ),

    (
        "183_hosca_kalin.wav",
        "Hoşça kalın."
    ),

    (
        "184_geri_donus.wav",
        "Finansal piyasalar hakkında daha detaylı bilgi almak "
        "veya yatırım uzmanımızla görüşmek isterseniz "
        "bu numaradan bize geri dönüş sağlayabilirsiniz."
    ),

    (
        "185_kapanis_full.wav",
        "Finansal piyasalar hakkında daha detaylı bilgi almak "
        "veya yatırım uzmanımızla görüşmek isterseniz "
        "bu numaradan bize geri dönüş sağlayabilirsiniz. "
        "Vaktinizi ayırdığınız için teşekkür ederim, iyi günler dilerim."
    ),

    # --------------------------------------------------------
    # SEÇİMLİ / DÜŞÜK DİRENÇLİ SORULAR
    # --------------------------------------------------------

    (
        "190_secim_doviz_altin.wav",
        "Daha çok döviz tarafını mı takip ediyorsunuz, "
        "yoksa altın ve ABD hisseleri mi ilginizi çekiyor?"
    ),

    (
        "191_secim_aktif.wav",
        "Piyasaları aktif olarak mı takip ediyorsunuz, "
        "yoksa önemli gelişmeler olduğunda mı bakıyorsunuz?"
    ),

    (
        "192_secim_deneyim.wav",
        "Daha önce işlem yaptınız mı, "
        "yoksa şu anda daha çok araştırma aşamasında mısınız?"
    ),

    (
        "193_secim_kendi_uzman.wav",
        "Piyasa kararlarınızı daha çok kendiniz mi değerlendiriyorsunuz, "
        "yoksa uzman görüşlerinden de yararlanıyor musunuz?"
    ),

    (
        "194_secim_vade.wav",
        "Daha çok kısa vadeli hareketleri mi takip ediyorsunuz, "
        "yoksa uzun vadeli gelişmeler sizin için daha önemli?"
    ),

    (
        "195_secim_konu.wav",
        "Önce forex tarafından mı başlayalım, "
        "yoksa genel piyasalardan mı?"
    ),
]


print("=" * 60)
print("HANDE SABIT SES KUTUPHANESI")
print("Voice: F2 | Lang: tr | Steps: 12 | Speed: 1.0")
print("Toplam:", len(phrases), "ses")
print("=" * 60)

success = 0
failed = 0

for index, (filename, text) in enumerate(phrases, start=1):

    output_file = OUTPUT_DIR / filename

    print(f"\n[{index}/{len(phrases)}] {filename}")
    print(text)

    try:
        wav, _ = tts.synthesize(
            text=text,
            voice_style=voice,
            lang="tr",
            total_steps=12,
            speed=1.0,
            silence_duration=0.25,
            verbose=False,
        )

        tts.save_audio(wav, str(output_file))

        print("OK")
        success += 1

    except Exception as e:
        print("HATA:", repr(e))
        failed += 1


print("\n" + "=" * 60)
print("ISLEM TAMAMLANDI")
print("Basarili:", success)
print("Hatali:", failed)
print("Klasor:", OUTPUT_DIR.resolve())
print("=" * 60)