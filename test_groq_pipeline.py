import os
import time
from pathlib import Path

import httpx
from dotenv import load_dotenv


load_dotenv()

# ============================================================
# AYARLAR
# ============================================================

GROQ_API_KEY = os.getenv("GROQ_API_KEY")

STT_MODEL = "whisper-large-v3"
BRAIN_MODEL = "openai/gpt-oss-120b"

STT_URL = "https://api.groq.com/openai/v1/audio/transcriptions"
CHAT_URL = "https://api.groq.com/openai/v1/chat/completions"

TTS_URL = "http://127.0.0.1:8765/tts"

PROJECT_DIR = Path(__file__).resolve().parent

INBOUND_DIR = PROJECT_DIR / "voice_output" / "inbound"
DYNAMIC_DIR = PROJECT_DIR / "voice_output" / "dynamic"

DYNAMIC_DIR.mkdir(parents=True, exist_ok=True)


# ============================================================
# HANDE SYSTEM PROMPT
# ============================================================

SYSTEM_PROMPT = """
Sen Hande'sin. Finxpro adına Türkçe outbound telefon görüşmesi yapan
profesyonel bir müşteri temsilcisisin.

Finxpro yurtdışı merkezli bir aracı kurumdur.
Finxpro SPK tarafından denetlenmez.

Doğrulanmamış lisans, regülatör, minimum yatırım, kaldıraç,
spread, komisyon veya para çekme bilgisi uydurma.

Amaç:
- müşterinin piyasa ilgisini ve deneyimini anlamak
- doğal ve kısa konuşmak
- uygun müşteriyi yatırım uzmanına yönlendirmek

Kurallar:
- Türkçe konuş.
- 1-2 kısa cümle kullan.
- Mümkünse 30 kelimeyi geçme.
- Garanti kazanç veya risksiz yatırım vaat etme.
- Bilmediğin şirket bilgisini uydurma.

ÖNEMLİ:
Müşteri yalnızca bir piyasayı takip ettiğini söylüyorsa
aktif işlem yaptığını varsayma.

Örneğin müşteri:
"Altın piyasasını takip ediyorum."

derse şu tarz bir ayrım sorusu sor:
"Altını daha çok takip mi ediyorsunuz, yoksa aktif işlem de yapıyor musunuz?"

Müşteri geçmişte kayıp yaşamışsa empati kur ve nedeni anlamaya çalış.

Müşteri müsait değilse uygun zamanı sor.

Müşteri yatırım istemediğini ilk kez söylüyorsa
en fazla bir nazik soru sor.

Müşteri bir daha aranmak istemediğini söylüyorsa görüşmeyi bitir.

Müşteri açıkça uzmanla görüşmek isterse:
<TRANSFER_TO_HUMAN>

Görüşme gerçekten bitecekse:
<END_OF_CALL>

Soru soruyorsan <END_OF_CALL> kullanma.

Transfer kabul edilmediyse <TRANSFER_TO_HUMAN> kullanma.

SPK sorusuna:
"Finxpro yurtdışı merkezli bir aracı kurum olduğu için
SPK tarafından denetlenmiyor."
anlamında cevap ver.

Bilmediğin bir şirket bilgisi sorulursa:
"Bu konuda size yanlış bilgi vermek istemem.
Güncel bilgiyi yatırım uzmanımızdan teyit edebiliriz."
anlamında cevap ver.
"""


# ============================================================
# SON MÜŞTERİ WAV DOSYASINI BUL
# ============================================================

def find_latest_wav():
    wav_files = list(INBOUND_DIR.glob("*.wav"))

    if not wav_files:
        raise RuntimeError(
            f"WAV bulunamadi: {INBOUND_DIR}"
        )

    return max(
        wav_files,
        key=lambda path: path.stat().st_mtime
    )


# ============================================================
# 1. GROQ STT
# ============================================================

def transcribe(wav_path):

    print()
    print("=" * 60)
    print("1) GROQ STT")
    print("=" * 60)

    print("Model:", STT_MODEL)
    print("Dosya:", wav_path)

    start = time.perf_counter()

    with wav_path.open("rb") as audio_file:

        response = httpx.post(
            STT_URL,
            headers={
                "Authorization": f"Bearer {GROQ_API_KEY}"
            },
            files={
                "file": (
                    wav_path.name,
                    audio_file,
                    "audio/wav",
                )
            },
            data={
                "model": STT_MODEL,
                "language": "tr",
                "response_format": "json",
            },
            timeout=60,
        )

    elapsed = time.perf_counter() - start

    if response.status_code != 200:
        raise RuntimeError(
            f"STT HTTP {response.status_code}: "
            f"{response.text}"
        )

    text = response.json()["text"].strip()

    print(f"STT sure: {elapsed:.2f} sn")

    print()
    print("MUSTERI:")
    print(text)

    return text, elapsed


# ============================================================
# 2. GROQ BEYIN
# ============================================================

def brain(user_text):

    print()
    print("=" * 60)
    print("2) GROQ BEYIN")
    print("=" * 60)

    print("Model:", BRAIN_MODEL)

    payload = {
        "model": BRAIN_MODEL,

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

        "max_completion_tokens": 300,
    }

    for attempt in range(1, 6):

        start = time.perf_counter()

        response = httpx.post(
            CHAT_URL,

            headers={
                "Authorization": f"Bearer {GROQ_API_KEY}",
                "Content-Type": "application/json",
            },

            json=payload,

            timeout=60,
        )

        elapsed = time.perf_counter() - start

        if response.status_code == 200:

            data = response.json()

            text = (
                data["choices"][0]["message"]["content"]
                or ""
            ).strip()

            usage = data.get("usage", {})

            print(f"Beyin sure: {elapsed:.2f} sn")

            print(
                "Token:",
                f"input={usage.get('prompt_tokens')}",
                f"output={usage.get('completion_tokens')}",
                f"total={usage.get('total_tokens')}",
            )

            print()
            print("HANDE METIN:")
            print(text)

            return text, elapsed

        if response.status_code == 429:

            print(
                f"Groq rate limit - deneme {attempt}/5"
            )

            time.sleep(2)
            continue

        raise RuntimeError(
            f"Beyin HTTP {response.status_code}: "
            f"{response.text}"
        )

    raise RuntimeError(
        "Groq 5 denemede cevap veremedi."
    )


# ============================================================
# KONTROL TOKENLARINI SES METNINDEN AYIR
# ============================================================

def extract_control_tokens(text):

    transfer = "<TRANSFER_TO_HUMAN>" in text
    end_call = "<END_OF_CALL>" in text

    spoken_text = (
        text
        .replace("<TRANSFER_TO_HUMAN>", "")
        .replace("<END_OF_CALL>", "")
        .strip()
    )

    return spoken_text, transfer, end_call


# ============================================================
# 3. SUPERTONIC F2
# ============================================================

def synthesize(text):

    if not text:
        raise RuntimeError(
            "Supertonic'e gonderilecek metin bos."
        )

    print()
    print("=" * 60)
    print("3) SUPERTONIC F2 / HANDE")
    print("=" * 60)

    print("Metin:")
    print(text)

    start = time.perf_counter()

    response = httpx.post(
        TTS_URL,
        json={
            "text": text,
        },
        timeout=120,
    )

    elapsed = time.perf_counter() - start

    if response.status_code != 200:
        raise RuntimeError(
            f"TTS HTTP {response.status_code}: "
            f"{response.text}"
        )

    # Servis WAV dosyasını direkt döndürüyorsa:
    content_type = response.headers.get(
        "content-type",
        ""
    ).lower()

    if (
        "audio" in content_type
        or response.content[:4] == b"RIFF"
    ):

        timestamp = int(time.time() * 1000)

        output_path = (
            DYNAMIC_DIR
            / f"hande_reply_{timestamp}.wav"
        )

        output_path.write_bytes(
            response.content
        )

        print(f"TTS sure: {elapsed:.2f} sn")
        print("WAV:", output_path)

        return output_path, elapsed

    # Servis JSON içinde dosya yolu döndürüyorsa:
    try:
        data = response.json()

        possible_path = (
            data.get("path")
            or data.get("file")
            or data.get("file_path")
            or data.get("wav_path")
        )

        if possible_path:

            output_path = Path(possible_path)

            if not output_path.is_absolute():
                output_path = PROJECT_DIR / output_path

            if not output_path.exists():
                raise RuntimeError(
                    f"TTS dosyasi bulunamadi: "
                    f"{output_path}"
                )

            print(f"TTS sure: {elapsed:.2f} sn")
            print("WAV:", output_path)

            return output_path, elapsed

        raise RuntimeError(
            f"Supertonic beklenmeyen JSON dondurdu: "
            f"{data}"
        )

    except ValueError:

        raise RuntimeError(
            "Supertonic cevabi WAV veya JSON degil. "
            f"Content-Type: {content_type}"
        )


# ============================================================
# MAIN
# ============================================================

def main():

    if not GROQ_API_KEY:
        raise RuntimeError(
            "GROQ_API_KEY .env icinde bulunamadi."
        )

    total_start = time.perf_counter()

    # --------------------------------------------------------
    # Müşteri kaydı
    # --------------------------------------------------------

    wav_path = find_latest_wav()

    # --------------------------------------------------------
    # STT
    # --------------------------------------------------------

    customer_text, stt_time = transcribe(
        wav_path
    )

    # --------------------------------------------------------
    # Beyin
    # --------------------------------------------------------

    raw_hande_text, brain_time = brain(
        customer_text
    )

    # --------------------------------------------------------
    # Kontrol tokenları
    # --------------------------------------------------------

    (
        spoken_text,
        transfer,
        end_call,

    ) = extract_control_tokens(
        raw_hande_text
    )

    print()
    print("KONTROL:")
    print("Transfer:", transfer)
    print("End call:", end_call)

    # --------------------------------------------------------
    # TTS
    # --------------------------------------------------------

    output_wav, tts_time = synthesize(
        spoken_text
    )

    total_time = (
        time.perf_counter()
        - total_start
    )

    # --------------------------------------------------------
    # SONUÇ
    # --------------------------------------------------------

    print()
    print("=" * 60)
    print("PIPELINE BASARILI")
    print("=" * 60)

    print()
    print("MUSTERI:")
    print(customer_text)

    print()
    print("HANDE:")
    print(spoken_text)

    print()
    print("WAV:")
    print(output_wav)

    print()
    print("SURELER:")
    print(f"STT:    {stt_time:.2f} sn")
    print(f"Beyin:  {brain_time:.2f} sn")
    print(f"TTS:    {tts_time:.2f} sn")
    print(f"Toplam: {total_time:.2f} sn")

    print()
    print("AKSIYONLAR:")
    print(f"TRANSFER_TO_HUMAN = {transfer}")
    print(f"END_OF_CALL       = {end_call}")
    print()


if __name__ == "__main__":
    main()