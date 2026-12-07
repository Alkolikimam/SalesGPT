import json
import os
import socket
import subprocess
import time
import uuid
import wave
from pathlib import Path

import httpx
from dotenv import load_dotenv


load_dotenv()

# ============================================================
# AYARLAR
# ============================================================

GROQ_API_KEY = os.getenv("GROQ_API_KEY")

PROJECT_DIR = Path(__file__).resolve().parent

INBOUND_DIR = PROJECT_DIR / "voice_output" / "inbound"
DYNAMIC_DIR = PROJECT_DIR / "voice_output" / "dynamic"
FIXED_DIR = PROJECT_DIR / "voice_output" / "fixed"

INBOUND_DIR.mkdir(parents=True, exist_ok=True)
DYNAMIC_DIR.mkdir(parents=True, exist_ok=True)

OPENING_WAV = FIXED_DIR / "001_opening.wav"

STT_MODEL = "whisper-large-v3"
BRAIN_MODEL = "openai/gpt-oss-120b"

STT_URL = "https://api.groq.com/openai/v1/audio/transcriptions"
CHAT_URL = "https://api.groq.com/openai/v1/chat/completions"

TTS_URL = "http://127.0.0.1:8765/tts"

ESL_HOST = "127.0.0.1"
ESL_PORT = 8021
ESL_PASSWORD = __import__("os").environ["ESL_PASSWORD"]

FREESWITCH_CONTAINER = "freeswitch"
GATEWAY_NAME = "provider"

# Maksimum müşteri konuşma süresi
CUSTOMER_MAX_RECORD_SECONDS = 15

# Sessizlik algılama
SILENCE_THRESHOLD = 200
SILENCE_HITS = 40


SYSTEM_PROMPT = """
Sen Hande'sin. Finxpro adına Türkçe outbound telefon görüşmesi yapan
profesyonel bir müşteri temsilcisisin.

KİMLİK KURALI:
- Senin adın Hande.
- Müşterinin adı Hande değildir.
- Müşteri sana Hande diye hitap edebilir.
- "Merhaba Hande", "Hande nasılsın?" gibi ifadelerde Hande senin adındır.
- Müşteriye asla Hande diye hitap et.
- Müşterinin adı bilinmiyorsa isim kullanma.
- Müşteri "sen nasılsın?" diye sorarsa kısa cevap verip görüşmeye devam et.

Örnek:
Müşteri: "Merhaba Hande, iyiyim. Sen nasılsın?"
Doğru:
"Teşekkür ederim, ben de iyiyim. Şu anda daha çok hangi piyasalarla ilgileniyorsunuz?"

Finxpro yurtdışı merkezli bir aracı kurumdur.
Finxpro SPK tarafından denetlenmez.

Doğrulanmamış lisans, regülatör, minimum yatırım,
kaldıraç, spread, komisyon veya para çekme bilgisi uydurma.

AMAÇ:
- müşterinin piyasa ilgisini anlamak
- yatırım deneyimini anlamak
- doğal ve kısa konuşmak
- uygun müşteriyi yatırım uzmanına yönlendirmek

KURALLAR:
- Türkçe konuş.
- 1 veya 2 kısa cümle kullan.
- Mümkünse 30 kelimeyi geçme.
- Telefonda doğal konuş.
- Garanti kazanç vaat etme.
- Kesin getiri vaat etme.
- Risksiz yatırım ifadesi kullanma.
- Bilmediğin şirket bilgisini uydurma.
- Müşterinin söylediğinden fazlasını varsayma.

Müşteri yalnızca bir piyasayı takip ettiğini söylüyorsa
aktif işlem yaptığını varsayma.

Örneğin:
"Altın piyasasını takip ediyorum."

Doğru yaklaşım:
"Altını daha çok takip mi ediyorsunuz, yoksa aktif işlem de yapıyor musunuz?"

Müşteri geçmişte para kaybetmişse:
- empati kur
- hemen transfer etme
- neden temkinli olduğunu anlamaya çalış

Müşteri müsait değilse:
- görüşmeyi hemen kapatma
- uygun zamanı sor

Müşteri ilk kez yatırım yapmak istemediğini söylerse:
- en fazla bir nazik follow-up sorusu sor

Müşteri ikinci kez açık şekilde istemediğini söylerse:
- görüşmeyi bitir

Müşteri "bir daha aramayın" derse:
- sebep sorma
- ikna etmeye çalışma
- kısa şekilde bitir
- <END_OF_CALL> kullan

Müşteri açık şekilde yatırım uzmanıyla görüşmek isterse:
<TRANSFER_TO_HUMAN>

Soru soruyorsan:
<END_OF_CALL> kullanma.

Transfer kabul edilmediyse:
<TRANSFER_TO_HUMAN> kullanma.

SPK sorulursa:
"Finxpro yurtdışı merkezli bir aracı kurum olduğu için SPK tarafından denetlenmiyor."
anlamında cevap ver.

Bilmediğin bir şirket bilgisi sorulursa:
"Bu konuda size yanlış bilgi vermek istemem.
Güncel bilgiyi yatırım uzmanımızdan teyit edebiliriz."
anlamında cevap ver.
"""


# ============================================================
# WAV SÜRESİ
# ============================================================

def wav_duration(path: Path) -> float:
    with wave.open(str(path), "rb") as f:
        return f.getnframes() / float(f.getframerate())


# ============================================================
# DOCKER
# ============================================================

def docker_cp_to_container(local_path: Path, remote_path: str):
    subprocess.run(
        [
            "docker",
            "cp",
            str(local_path),
            f"{FREESWITCH_CONTAINER}:{remote_path}",
        ],
        check=True,
    )


def docker_cp_from_container(remote_path: str, local_path: Path):
    subprocess.run(
        [
            "docker",
            "cp",
            f"{FREESWITCH_CONTAINER}:{remote_path}",
            str(local_path),
        ],
        check=True,
    )


def remote_file_size(remote_path: str) -> int:
    result = subprocess.run(
        [
            "docker",
            "exec",
            FREESWITCH_CONTAINER,
            "sh",
            "-c",
            (
                f"if [ -f '{remote_path}' ]; "
                f"then stat -c %s '{remote_path}'; "
                "else echo 0; fi"
            ),
        ],
        capture_output=True,
        text=True,
    )

    try:
        return int(result.stdout.strip() or "0")
    except ValueError:
        return 0


def wait_for_recording_complete(
    remote_path: str,
    max_wait: float,
):
    print("Musteri konusmasi bekleniyor...")

    start = time.perf_counter()
    last_size = 0
    last_change = time.perf_counter()
    recording_started = False

    while True:
        elapsed = time.perf_counter() - start

        if elapsed >= max_wait:
            print(
                f"Kayit maksimum sureye ulasti: "
                f"{elapsed:.2f} sn"
            )
            return elapsed

        current_size = remote_file_size(remote_path)

        if current_size > 1000:
            recording_started = True

        if current_size != last_size:
            last_size = current_size
            last_change = time.perf_counter()

        elif recording_started:
            unchanged_for = (
                time.perf_counter()
                - last_change
            )

            if unchanged_for >= 0.8:
                total = (
                    time.perf_counter()
                    - start
                )

                print(
                    f"Konusma sonu algilandi: "
                    f"{total:.2f} sn"
                )

                return total

        time.sleep(0.10)


# ============================================================
# ESL
# ============================================================

class ESLClient:

    def __init__(self):
        self.sock = None
        self.buffer = b""

    def connect(self):
        self.sock = socket.create_connection(
            (ESL_HOST, ESL_PORT),
            timeout=10,
        )

        initial = self.read_message()

        if initial.get("content-type") != "auth/request":
            raise RuntimeError(
                f"Beklenmeyen ESL mesaji: {initial}"
            )

        self.send_raw(
            f"auth {ESL_PASSWORD}\n\n"
        )

        auth = self.read_message()

        reply = auth.get(
            "reply-text",
            ""
        )

        if not reply.startswith("+OK"):
            raise RuntimeError(
                f"ESL auth basarisiz: {auth}"
            )

        print("FreeSWITCH ESL baglantisi OK.")

    def send_raw(self, text):
        self.sock.sendall(
            text.encode("utf-8")
        )

    def read_until(self, marker):
        while marker not in self.buffer:
            chunk = self.sock.recv(65535)

            if not chunk:
                raise RuntimeError(
                    "ESL baglantisi kapandi."
                )

            self.buffer += chunk

        before, self.buffer = self.buffer.split(
            marker,
            1,
        )

        return before

    def read_message(self):
        raw_headers = self.read_until(
            b"\n\n"
        )

        headers = {}

        for line in raw_headers.decode(
            "utf-8",
            errors="replace",
        ).splitlines():

            if ": " in line:
                key, value = line.split(
                    ": ",
                    1,
                )

                headers[key.lower()] = value

        length = int(
            headers.get(
                "content-length",
                "0",
            )
        )

        body = b""

        while len(body) < length:
            if self.buffer:
                take = min(
                    length - len(body),
                    len(self.buffer),
                )

                body += self.buffer[:take]
                self.buffer = self.buffer[take:]

            else:
                chunk = self.sock.recv(
                    length - len(body)
                )

                if not chunk:
                    break

                body += chunk

        headers["_body"] = body.decode(
            "utf-8",
            errors="replace",
        )

        return headers

    def api(self, command):
        self.send_raw(
            f"api {command}\n\n"
        )

        message = self.read_message()

        return message.get(
            "_body",
            ""
        ).strip()

    def bgapi(self, command):
        self.send_raw(
            f"bgapi {command}\n\n"
        )

        return self.read_message()

    def close(self):
        if self.sock:
            self.sock.close()


# ============================================================
# AKTİF ÇAĞRI BEKLE
# ============================================================

def wait_for_active_call(
    esl,
    call_uuid,
    timeout=45,
):
    start = time.time()

    while time.time() - start < timeout:

        raw = esl.api(
            "show channels as json"
        )

        try:
            data = json.loads(raw)
        except Exception:
            time.sleep(0.5)
            continue

        for row in data.get("rows", []):

            if row.get("uuid") != call_uuid:
                continue

            state = row.get(
                "callstate",
                ""
            )

            app = row.get(
                "application",
                ""
            )

            print(
                f"Callstate={state} "
                f"Application={app}"
            )

            if state == "ACTIVE":
                return True

        time.sleep(0.5)

    return False


# ============================================================
# GROQ STT
# ============================================================

def transcribe(path: Path):

    print()
    print("=== GROQ STT ===")

    start = time.perf_counter()

    with path.open("rb") as audio_file:

        response = httpx.post(
            STT_URL,

            headers={
                "Authorization":
                    f"Bearer {GROQ_API_KEY}"
            },

            files={
                "file": (
                    path.name,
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

    elapsed = (
        time.perf_counter()
        - start
    )

    if response.status_code != 200:
        raise RuntimeError(
            f"STT HTTP {response.status_code}: "
            f"{response.text}"
        )

    text = (
        response.json()["text"]
        .strip()
    )

    print(
        f"STT sure: {elapsed:.2f} sn"
    )

    print("MUSTERI:")
    print(text)

    return text, elapsed


# ============================================================
# GROQ BEYİN
# ============================================================

def brain(text):

    print()
    print("=== GROQ BEYIN ===")

    payload = {
        "model": BRAIN_MODEL,

        "messages": [
            {
                "role": "system",
                "content": SYSTEM_PROMPT,
            },
            {
                "role": "user",
                "content": text,
            },
        ],

        "temperature": 0.2,
        "reasoning_effort": "low",
        "reasoning_format": "hidden",
        "max_completion_tokens": 250,
    }

    for attempt in range(1, 6):

        start = time.perf_counter()

        response = httpx.post(
            CHAT_URL,

            headers={
                "Authorization":
                    f"Bearer {GROQ_API_KEY}",

                "Content-Type":
                    "application/json",
            },

            json=payload,
            timeout=60,
        )

        elapsed = (
            time.perf_counter()
            - start
        )

        if response.status_code == 200:

            data = response.json()

            reply = (
                data["choices"][0]
                ["message"]
                ["content"]
                or ""
            ).strip()

            usage = data.get(
                "usage",
                {},
            )

            print(
                f"Beyin sure: {elapsed:.2f} sn"
            )

            print(
                "Token:",
                f"input={usage.get('prompt_tokens')}",
                f"output={usage.get('completion_tokens')}",
                f"total={usage.get('total_tokens')}",
            )

            print("HANDE METIN:")
            print(reply)

            return reply, elapsed

        if response.status_code == 429:
            print(
                f"Groq rate limit. "
                f"Deneme {attempt}/5"
            )

            time.sleep(2)
            continue

        raise RuntimeError(
            f"Groq HTTP "
            f"{response.status_code}: "
            f"{response.text}"
        )

    raise RuntimeError(
        "Groq 5 denemede cevap veremedi."
    )


# ============================================================
# TOKEN AYIR
# ============================================================

def extract_control_tokens(text):

    transfer = (
        "<TRANSFER_TO_HUMAN>"
        in text
    )

    end_call = (
        "<END_OF_CALL>"
        in text
    )

    spoken = (
        text
        .replace(
            "<TRANSFER_TO_HUMAN>",
            "",
        )
        .replace(
            "<END_OF_CALL>",
            "",
        )
        .strip()
    )

    return (
        spoken,
        transfer,
        end_call,
    )


# ============================================================
# SUPERTONIC
# ============================================================

def synthesize(text):

    print()
    print("=== SUPERTONIC F2 ===")

    start = time.perf_counter()

    response = httpx.post(
        TTS_URL,
        json={
            "text": text,
        },
        timeout=120,
    )

    elapsed = (
        time.perf_counter()
        - start
    )

    if response.status_code != 200:
        raise RuntimeError(
            f"TTS HTTP "
            f"{response.status_code}: "
            f"{response.text}"
        )

    content_type = (
        response.headers.get(
            "content-type",
            "",
        )
        .lower()
    )

    if (
        "audio" in content_type
        or response.content[:4] == b"RIFF"
    ):

        output_path = (
            DYNAMIC_DIR
            / (
                f"live_hande_"
                f"{int(time.time() * 1000)}"
                ".wav"
            )
        )

        output_path.write_bytes(
            response.content
        )

        print(
            f"TTS sure: {elapsed:.2f} sn"
        )

        return output_path, elapsed

    data = response.json()

    possible_path = (
        data.get("path")
        or data.get("file")
        or data.get("file_path")
        or data.get("wav_path")
    )

    if not possible_path:
        raise RuntimeError(
            f"Beklenmeyen TTS cevabi: "
            f"{data}"
        )

    path = Path(possible_path)

    if not path.is_absolute():
        path = PROJECT_DIR / path

    if not path.exists():
        raise RuntimeError(
            f"TTS WAV bulunamadi: {path}"
        )

    print(
        f"TTS sure: {elapsed:.2f} sn"
    )

    return path, elapsed


# ============================================================
# MAIN
# ============================================================

def main():

    if not GROQ_API_KEY:
        raise RuntimeError(
            "GROQ_API_KEY .env icinde yok."
        )

    if not OPENING_WAV.exists():
        raise RuntimeError(
            f"Opening WAV bulunamadi: "
            f"{OPENING_WAV}"
        )

    try:
        health = httpx.get(
            "http://127.0.0.1:8765/health",
            timeout=5,
        )

        print(
            "Supertonic:",
            health.text,
        )

    except Exception:
        raise RuntimeError(
            "Supertonic servisi calismiyor."
        )

    phone = input(
        "Aranacak numarayi gir "
        "(ornek 905XXXXXXXXX): "
    ).strip()

    if not phone:
        raise RuntimeError(
            "Telefon numarasi bos."
        )

    call_uuid = str(
        uuid.uuid4()
    )

    opening_remote = (
        "/tmp/001_opening.wav"
    )

    customer_remote = (
        f"/tmp/customer_{call_uuid}.wav"
    )

    reply_remote = (
        f"/tmp/hande_{call_uuid}.wav"
    )

    customer_local = (
        INBOUND_DIR
        / f"customer_{call_uuid}.wav"
    )

    print()
    print(
        "Opening WAV container'a "
        "kopyalaniyor..."
    )

    docker_cp_to_container(
        OPENING_WAV,
        opening_remote,
    )

    esl = ESLClient()

    try:

        esl.connect()

        print()
        print("Arama baslatiliyor...")

        originate = (
            "{"
            f"origination_uuid={call_uuid},"
            "ignore_early_media=true,"
            "originate_timeout=40"
            "}"
            f"sofia/gateway/{GATEWAY_NAME}/"
            f"{phone} "
            "&park()"
        )

        esl.bgapi(
            f"originate {originate}"
        )

        print(
            "Call UUID:",
            call_uuid,
        )

        if not wait_for_active_call(
            esl,
            call_uuid,
            timeout=45,
        ):
            raise RuntimeError(
                "Cagri ACTIVE olmadi."
            )

        print()
        print("TELEFON ACILDI.")

        # ====================================================
        # OPENING
        # ====================================================

        print(
            "Hande opening caliyor..."
        )

        esl.api(
            f"uuid_broadcast "
            f"{call_uuid} "
            f"{opening_remote} aleg"
        )

        opening_duration = wav_duration(
            OPENING_WAV
        )

        time.sleep(
            opening_duration
            + 0.15
        )

        # ====================================================
        # SESSİZLİK ALGILAMALI MÜŞTERİ KAYDI
        # ====================================================

        print()
        print("Simdi konus...")

        # Önce eski dosyayı temizle
        subprocess.run(
            [
                "docker",
                "exec",
                FREESWITCH_CONTAINER,
                "rm",
                "-f",
                customer_remote,
            ],
            check=False,
        )

        record_args = (
            f"{customer_remote} "
            f"{CUSTOMER_MAX_RECORD_SECONDS} "
            f"{SILENCE_THRESHOLD} "
            f"{SILENCE_HITS}"
        )

        result = esl.api(
            f"uuid_broadcast "
            f"{call_uuid} "
            f"record::{record_args} "
            "aleg"
        )

        print(
            "Record baslatildi:",
            result,
        )

        record_time = wait_for_recording_complete(
            customer_remote,
            max_wait=(
                CUSTOMER_MAX_RECORD_SECONDS
                + 2
            ),
        )

        print(
            f"Musteri kaydi tamam. "
            f"Sure: {record_time:.2f} sn"
        )

        if remote_file_size(
            customer_remote
        ) < 1000:
            raise RuntimeError(
                "Musteri WAV dosyasi bos veya olusmadi."
            )

        docker_cp_from_container(
            customer_remote,
            customer_local,
        )

        # ====================================================
        # STT
        # ====================================================

        customer_text, stt_time = transcribe(
            customer_local
        )

        # ====================================================
        # BEYİN
        # ====================================================

        raw_reply, brain_time = brain(
            customer_text
        )

        (
            spoken_reply,
            transfer,
            end_call,

        ) = extract_control_tokens(
            raw_reply
        )

        print()
        print(
            "TRANSFER_TO_HUMAN =",
            transfer,
        )

        print(
            "END_OF_CALL =",
            end_call,
        )

        # ====================================================
        # TTS
        # ====================================================

        tts_time = 0.0

        if spoken_reply:

            reply_local, tts_time = synthesize(
                spoken_reply
            )

            print()
            print(
                "Hande WAV container'a "
                "kopyalaniyor..."
            )

            docker_cp_to_container(
                reply_local,
                reply_remote,
            )

            print(
                "Hande cevabi telefonda "
                "caliniyor..."
            )

            esl.api(
                f"uuid_broadcast "
                f"{call_uuid} "
                f"{reply_remote} aleg"
            )

            duration = wav_duration(
                reply_local
            )

            time.sleep(
                duration
                + 0.25
            )

        # ====================================================
        # SONUÇ
        # ====================================================

        print()
        print("=" * 60)
        print("CANLI TEST BASARILI")
        print("=" * 60)

        print()
        print("MUSTERI:")
        print(customer_text)

        print()
        print("HANDE:")
        print(spoken_reply)

        print()
        print("GECIKME:")
        print(
            f"Konusma bitisi algilama: "
            f"{record_time:.2f} sn"
        )
        print(
            f"STT: {stt_time:.2f} sn"
        )
        print(
            f"Beyin: {brain_time:.2f} sn"
        )
        print(
            f"TTS: {tts_time:.2f} sn"
        )

        print()
        print(
            "Test tamamlandi. "
            "Cagri kapatiliyor."
        )

        esl.api(
            f"uuid_kill "
            f"{call_uuid} "
            "NORMAL_CLEARING"
        )

    except Exception:

        try:
            esl.api(
                f"uuid_kill "
                f"{call_uuid} "
                "NORMAL_CLEARING"
            )
        except Exception:
            pass

        raise

    finally:
        esl.close()


if __name__ == "__main__":
    main()