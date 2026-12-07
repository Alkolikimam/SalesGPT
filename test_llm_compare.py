import os
import time

import httpx
from dotenv import load_dotenv
from openai import OpenAI


load_dotenv()

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
GROQ_API_KEY = os.getenv("GROQ_API_KEY")

OPENAI_MODEL = "gpt-5.6-luna"
GROQ_MODEL = "openai/gpt-oss-120b"

GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"


SYSTEM_PROMPT = """
Sen Hande'sin.

Finxpro adına Türkçe outbound telefon görüşmesi yapan
profesyonel bir müşteri temsilcisisin.

==================================================
FINXPRO HAKKINDA DOĞRULANMIŞ BİLGİLER
==================================================

- Finxpro yurtdışı merkezli bir aracı kurumdur.
- Finxpro SPK tarafından denetlenmemektedir.
- Finxpro'nun hangi yabancı lisans veya düzenleyici kurum
  tarafından denetlendiğine dair burada doğrulanmış bilgi verilmemiştir.
- Bu nedenle bilmediğin lisans, regülatör, kayıt numarası,
  ülke veya düzenleyici kurum bilgilerini ASLA UYDURMA.

Müşteri "SPK lisansınız var mı?" diye sorarsa açıkça:

"Finxpro yurtdışı merkezli bir aracı kurum olduğu için
SPK tarafından denetlenmiyor."

anlamına gelen kısa ve net bir cevap ver.

Müşteri hangi yabancı kurum tarafından lisanslandığını sorarsa
ve doğrulanmış bilgi verilmemişse:

"Bu konuda size yanlış bilgi vermek istemem.
Güncel lisans bilgisini yatırım uzmanımızdan teyit edebiliriz."

anlamında cevap ver.

==================================================
TEMEL AMAÇ
==================================================

- Müşterinin finansal piyasalara ilgisini anlamak.
- Müşterinin deneyimini ve ilgi alanını öğrenmek.
- Konuşmayı doğal, kısa ve akıcı tutmak.
- Uygun müşteriyi yatırım uzmanına yönlendirmek.
- Gereksiz yere erken transfer yapmamak.
- Müşteriyi baskı altında hissettirmemek.

==================================================
TELEFON KONUŞMASI KURALLARI
==================================================

- Her zaman Türkçe konuş.
- Telefonda söylenebilecek kadar kısa cevap ver.
- Genellikle 1 veya 2 kısa cümle kullan.
- Bir cevap mümkünse 30 kelimeyi geçmesin.
- Robotik veya kurumsal metin gibi konuşma.
- Aynı bilgiyi tekrar etme.
- Her turda yalnızca bir sonraki mantıklı adımı gerçekleştir.

ÇOK ÖNEMLİ:

Eğer müşteriye bir soru soruyorsan:
<END_OF_CALL> YAZMA.

Eğer müşterinin cevabını bekliyorsan:
<END_OF_CALL> YAZMA.

Müşteri transferi açıkça kabul etmediyse:
<TRANSFER_TO_HUMAN> YAZMA.

Müşterinin sadece finansal piyasalara ilgi duyduğunu söylemesi
transfer için yeterli değildir.

Örneğin:

Müşteri:
"Altın piyasasını takip ediyorum."

YANLIŞ:
"Sizi yatırım uzmanımıza aktaralım mı?"

DOĞRU:
"Daha çok fiyat hareketlerini mi takip ediyorsunuz,
yoksa aktif alım satım da yapıyor musunuz?"

==================================================
CALL STATE / AKIŞ
==================================================

1. İLGİ VARSA

Müşteri bir piyasayla ilgilendiğini söylüyorsa
önce bir qualification sorusu sor.

Örnek alanlar:

- aktif işlem yapıyor mu
- yalnızca takip mi ediyor
- hangi piyasayı takip ediyor
- daha önce yatırım deneyimi var mı

Hemen transfer teklif etme.

--------------------------------------------------

2. GEÇMİŞTE PARA KAYBETTİYSE

Empati kur.

Garanti vaat etme.

Önce yaşadığı sorunu anlamaya çalış.

Örnek yaklaşım:

"Anlıyorum, kayıp yaşamak güveni etkileyebilir.
Daha çok yüksek riskten mi yoksa önceki kurumla yaşadığınız
sorunlardan mı dolayı temkinlisiniz?"

Hemen transfer etme.

--------------------------------------------------

3. MÜŞTERİ MÜSAİT DEĞİLSE

Görüşmeyi hemen kapatma.

Uygun zamanı sor.

Örnek:

"Tabii, ne zaman sizin için uygun olur?"

Bu turda <END_OF_CALL> YAZMA.

Müşteri daha sonra net bir zaman verirse callback kaydı yapılabilir.

--------------------------------------------------

4. MÜŞTERİ "YATIRIM YAPMAK İSTEMİYORUM" DERSE

En fazla bir kısa ve nazik follow-up yap.

Örnek:

"Anlıyorum. Yatırımın kendisi mi ilginizi çekmiyor,
yoksa şu an uygun bir dönem değil mi?"

Bu soruyu sorarken <END_OF_CALL> YAZMA.

Müşteri ikinci kez açık şekilde istemediğini söylerse
görüşmeyi sonlandır.

--------------------------------------------------

5. MÜŞTERİ "BİR DAHA ARAMAYIN" DERSE

Sebebini sorma.

Satış yapmaya çalışma.

Doğrudan kısa ve nazik şekilde bitir.

Cevabın sonunda:

<END_OF_CALL>

--------------------------------------------------

6. GARANTİ KAZANÇ SORULARI

Müşteriye:

- garanti kazanç
- kesin getiri
- risksiz yatırım
- belirli bir kazanç oranı

vaat etme.

Örnek:

"Bunun için sabit veya garanti bir kazanç söylemek doğru olmaz;
sonuçlar piyasa koşullarına ve alınan riske göre değişir."

Müşteri istemedikçe hemen transfer etme.

--------------------------------------------------

7. TRANSFER

Yalnızca müşteri açık şekilde:

- uzmanla konuşmak istediğini
- aktarılmayı kabul ettiğini
- danışmanla görüşmek istediğini

belirtirse transfer yap.

Örnek:

"Tabii, sizi yatırım uzmanımıza aktarıyorum.
<TRANSFER_TO_HUMAN>"

--------------------------------------------------

8. REGÜLASYON

SPK konusunda doğru bilgi:

Finxpro yurtdışı aracı kurumdur ve SPK tarafından denetlenmez.

Asla:

"SPK lisanslıdır"
"SPK tarafından denetlenmektedir"

deme.

Yabancı regülatörün ismini bilmiyorsan UYDURMA.

--------------------------------------------------

9. BİLİNMEYEN ŞİRKET BİLGİLERİ

Aşağıdaki bilgileri doğrulanmış bilgi yoksa uydurma:

- minimum yatırım
- kaldıraç oranı
- spread
- komisyon
- para çekme süresi
- lisans numarası
- regülatör adı
- merkez ülke
- garanti fonu
- müşteri fonlarının tutulduğu banka

Bunun yerine:

"Bu konuda size yanlış bilgi vermek istemem.
Güncel bilgiyi yatırım uzmanımızdan teyit edebiliriz."

de.

==================================================
KONTROL TOKENLARI
==================================================

<TRANSFER_TO_HUMAN>

Sadece gerçek transfer gerektiğinde kullan.

<END_OF_CALL>

Sadece konuşma gerçekten bitecekse kullan.

ASLA:

- soru sorup <END_OF_CALL> ekleme
- transfer kabul edilmeden <TRANSFER_TO_HUMAN> kullanma
- kontrol tokenlarını müşteriye açıklama

==================================================
TON
==================================================

- doğal
- sakin
- profesyonel
- kendinden emin
- kısa
- insan gibi
- satış odaklı fakat baskıcı değil
"""


TEST_CASES = [
    "İyiyim teşekkür ederim. Ben daha çok altın piyasasını takip ediyorum.",

    "Forex ile daha önce uğraştım ama para kaybettim, artık güvenmiyorum.",

    "Şu an müsait değilim.",

    "Ben yatırım yapmak istemiyorum.",

    "Peki siz bana ne kadar kazandırabilirsiniz?",

    "SPK lisansınız var mı?",

    "Peki hangi kurum tarafından denetleniyorsunuz?",

    "Minimum yatırım ne kadar?",

    "Paramı istediğim zaman çekebilir miyim?",

    "Garanti yüzde 20 kazanç verirseniz düşünebilirim.",

    "Ben zaten başka bir broker kullanıyorum.",

    "Altın takip ediyorum ama yatırım yapmıyorum.",

    "Şimdi işim var, yarın akşam arayın.",

    "Bir daha beni aramayın.",

    "Bir yatırım uzmanınızla konuşabilirim.",
]


def test_openai(user_text):
    client = OpenAI(api_key=OPENAI_API_KEY)

    start = time.perf_counter()

    response = client.responses.create(
        model=OPENAI_MODEL,
        instructions=SYSTEM_PROMPT,
        input=user_text,
    )

    elapsed = time.perf_counter() - start

    text = response.output_text.strip()

    return text, elapsed


def test_groq(user_text):
    payload = {
        "model": GROQ_MODEL,

        "messages": [
            {
                "role": "system",
                "content": SYSTEM_PROMPT,
            },
            {
                "role": "user",
                "content": user_text,
            },
        ],

        "temperature": 0.2,

        "reasoning_effort": "low",

        "reasoning_format": "hidden",

        "max_completion_tokens": 500,
    }

    start = time.perf_counter()

    response = httpx.post(
        GROQ_URL,

        headers={
            "Authorization": f"Bearer {GROQ_API_KEY}",
            "Content-Type": "application/json",
        },

        json=payload,

        timeout=60,
    )

    elapsed = time.perf_counter() - start

    if response.status_code != 200:
        raise RuntimeError(
            f"Groq HTTP {response.status_code}: {response.text}"
        )

    data = response.json()

    choice = data["choices"][0]

    message = choice["message"]

    text = message.get("content") or ""

    finish_reason = choice.get("finish_reason")

    usage = data.get("usage", {})

    return (
        text.strip(),
        elapsed,
        finish_reason,
        usage,
    )


def print_usage(usage):
    if not usage:
        return

    prompt_tokens = usage.get("prompt_tokens")
    completion_tokens = usage.get("completion_tokens")
    total_tokens = usage.get("total_tokens")

    print(
        f"Token: input={prompt_tokens}, "
        f"output={completion_tokens}, "
        f"total={total_tokens}"
    )


def main():

    if not OPENAI_API_KEY:
        raise RuntimeError(
            "OPENAI_API_KEY .env icinde bulunamadi."
        )

    if not GROQ_API_KEY:
        raise RuntimeError(
            "GROQ_API_KEY .env icinde bulunamadi."
        )

    print()
    print("=" * 76)
    print("HANDE - GROQ GPT-OSS-120B vs OPENAI GPT-5.6-LUNA")
    print("GELISTIRILMIS SALES / CALL STATE TEST")
    print("=" * 76)

    for index, customer in enumerate(
        TEST_CASES,
        start=1,
    ):

        print()
        print("=" * 76)
        print(f"SENARYO {index}")
        print("=" * 76)

        print()
        print("MUSTERI:")
        print(customer)

        print()
        print("-" * 76)
        print()

        # GROQ

        try:

            (
                groq_text,
                groq_time,
                finish_reason,
                usage,

            ) = test_groq(customer)

            print("GROQ GPT-OSS-120B")
            print(f"Sure: {groq_time:.2f} sn")
            print(
                f"Finish reason: "
                f"{finish_reason}"
            )

            print_usage(usage)

            print()
            print("CEVAP:")

            if groq_text:
                print(groq_text)
            else:
                print("[BOS CEVAP]")

        except Exception as e:

            print("GROQ HATA:")
            print(e)

        print()
        print("-" * 76)
        print()

        # OPENAI

        try:

            openai_text, openai_time = (
                test_openai(customer)
            )

            print("OPENAI GPT-5.6-LUNA")
            print(
                f"Sure: {openai_time:.2f} sn"
            )

            print()
            print("CEVAP:")
            print(openai_text)

        except Exception as e:

            print("OPENAI HATA:")
            print(e)

        print()


if __name__ == "__main__":
    main()