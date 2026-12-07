import audioop
import json
import socket
import time
import uuid
import wave
from pathlib import Path


# ============================================================
# PROJE
# ============================================================

PROJECT_DIR = Path(__file__).resolve().parent

FIXED_DIR = PROJECT_DIR / "voice_output" / "fixed"

HOST_RECORDINGS_DIR = (
    PROJECT_DIR
    / "freeswitch-config"
    / "recordings"
)

HOST_RECORDINGS_DIR.mkdir(
    parents=True,
    exist_ok=True,
)

CONTAINER_RECORDINGS_DIR = "/etc/freeswitch/recordings"

OPENING_WAV = FIXED_DIR / "001_opening.wav"


# ============================================================
# FREESWITCH
# ============================================================

ESL_HOST = "127.0.0.1"
ESL_PORT = 8021
ESL_PASSWORD = __import__("os").environ["ESL_PASSWORD"]

GATEWAY_NAME = "provider"


# ============================================================
# RAW PCM / VAD
# ============================================================

SAMPLE_RATE = 8000
SAMPLE_WIDTH = 2
CHANNELS = 1

MAX_RECORD_SECONDS = 15.0

# Konuşma başladıktan sonra bu kadar sessizlik
# müşterinin turunu bitirir.
END_SILENCE_SECONDS = 0.70

# İlk gerçek RAW kalibrasyon değeri
SPEECH_RMS_THRESHOLD = 150

# "Alo" gibi kısa cevapları da yakala
MIN_SPEECH_SECONDS = 0.10

CHECK_INTERVAL = 0.05

# Son 200 ms incelenecek
TAIL_SECONDS = 0.20


# ============================================================
# WAV SÜRESİ
# ============================================================

def wav_duration(path: Path) -> float:
    with wave.open(str(path), "rb") as wf:
        return wf.getnframes() / float(wf.getframerate())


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

        if not auth.get(
            "reply-text",
            "",
        ).startswith("+OK"):
            raise RuntimeError(
                f"ESL auth basarisiz: {auth}"
            )

        print("FreeSWITCH ESL OK.")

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

            if ": " not in line:
                continue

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

        return self.read_message().get(
            "_body",
            "",
        ).strip()

    def bgapi(self, command):

        self.send_raw(
            f"bgapi {command}\n\n"
        )

        return self.read_message()

    def close(self):

        if self.sock:
            try:
                self.sock.close()
            except Exception:
                pass


# ============================================================
# CALL STATE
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
            time.sleep(0.25)
            continue

        for row in data.get("rows", []):

            if row.get("uuid") != call_uuid:
                continue

            state = row.get(
                "callstate",
                "",
            )

            app = row.get(
                "application",
                "",
            )

            print(
                f"Callstate: {state} "
                f"Application: {app}"
            )

            if state == "ACTIVE":
                return True

        time.sleep(0.25)

    return False


# ============================================================
# RAW PCM RMS
# ============================================================

def get_raw_tail_rms(
    path: Path,
):

    try:

        size = path.stat().st_size

        if size < 100:
            return 0, size

        bytes_per_second = (
            SAMPLE_RATE
            * SAMPLE_WIDTH
            * CHANNELS
        )

        tail_bytes = int(
            bytes_per_second
            * TAIL_SECONDS
        )

        read_size = min(
            size,
            tail_bytes,
        )

        with path.open("rb") as f:

            f.seek(
                max(
                    0,
                    size - read_size,
                )
            )

            pcm = f.read(
                read_size
            )

        if len(pcm) % 2:
            pcm = pcm[:-1]

        if not pcm:
            return 0, size

        rms = audioop.rms(
            pcm,
            SAMPLE_WIDTH,
        )

        return rms, size

    except (
        FileNotFoundError,
        PermissionError,
        OSError,
    ):
        return 0, 0


# ============================================================
# VAD
# ============================================================

def wait_for_customer_turn_end(
    raw_path: Path,
):

    start = time.perf_counter()

    speech_started = False
    speech_candidate_since = None
    last_voice_at = None

    max_rms = 0

    print()
    print("Musteriyi dinliyorum...")
    print(
        f"RMS threshold: {SPEECH_RMS_THRESHOLD}"
    )
    print()

    while True:

        now = time.perf_counter()
        elapsed = now - start

        if elapsed >= MAX_RECORD_SECONDS:

            print()
            print()
            print("MAKSIMUM KAYIT SURESINE ULASILDI.")
            print(f"Max RMS: {max_rms}")

            return elapsed

        if not raw_path.exists():

            time.sleep(
                CHECK_INTERVAL
            )

            continue

        rms, size = get_raw_tail_rms(
            raw_path
        )

        max_rms = max(
            max_rms,
            rms,
        )

        print(
            (
                f"\rSure: {elapsed:5.2f} | "
                f"RMS: {rms:5d} | "
                f"Max: {max_rms:5d} | "
                f"Bytes: {size:7d} | "
                f"Speech: {speech_started}"
            ),
            end="",
            flush=True,
        )

        # ====================================================
        # SES
        # ====================================================

        if rms >= SPEECH_RMS_THRESHOLD:

            last_voice_at = now

            if speech_candidate_since is None:
                speech_candidate_since = now

            candidate_duration = (
                now
                - speech_candidate_since
            )

            if (
                not speech_started
                and candidate_duration
                >= MIN_SPEECH_SECONDS
            ):

                speech_started = True

                print()
                print("KONUSMA BASLADI.")

        # ====================================================
        # SESSİZLİK
        # ====================================================

        else:

            if not speech_started:

                speech_candidate_since = None

            elif last_voice_at is not None:

                silence_duration = (
                    now
                    - last_voice_at
                )

                if (
                    silence_duration
                    >= END_SILENCE_SECONDS
                ):

                    print()
                    print()
                    print(
                        "KONUSMA SONU ALGILANDI."
                    )

                    print(
                        f"Sessizlik: "
                        f"{silence_duration:.2f} sn"
                    )

                    print(
                        f"Toplam dinleme: "
                        f"{elapsed:.2f} sn"
                    )

                    print(
                        f"Max RMS: "
                        f"{max_rms}"
                    )

                    return elapsed

        time.sleep(
            CHECK_INTERVAL
        )


# ============================================================
# MAIN
# ============================================================

def main():

    if not OPENING_WAV.exists():
        raise RuntimeError(
            f"Opening bulunamadi: {OPENING_WAV}"
        )

    phone = input(
        "Aranacak numara: "
    ).strip()

    if not phone:
        raise RuntimeError(
            "Telefon numarasi bos."
        )

    call_uuid = str(
        uuid.uuid4()
    )

    filename = (
        f"python_vad_{call_uuid}.raw"
    )

    recording_remote = (
        f"{CONTAINER_RECORDINGS_DIR}/"
        f"{filename}"
    )

    recording_local = (
        HOST_RECORDINGS_DIR
        / filename
    )

    recording_local.unlink(
        missing_ok=True
    )

    opening_remote = (
        "/tmp/001_opening.wav"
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
            f"sofia/gateway/"
            f"{GATEWAY_NAME}/"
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
        ):
            raise RuntimeError(
                "Cagri ACTIVE olmadi."
            )

        print()
        print("TELEFON ACILDI.")

        # ====================================================
        # OPENING
        # ====================================================

        print()
        print(
            "Hande opening caliyor..."
        )

        esl.api(
            f"uuid_broadcast "
            f"{call_uuid} "
            f"{opening_remote} aleg"
        )

        opening_seconds = wav_duration(
            OPENING_WAV
        )

        print(
            f"Opening suresi: "
            f"{opening_seconds:.2f} sn"
        )

        time.sleep(
            opening_seconds
            + 0.15
        )

        # ====================================================
        # RAW RECORD
        # ====================================================

        print()
        print("RAW KAYIT BASLIYOR.")
        print(
            "Bir cumle soyle ve sonra sus."
        )

        start_reply = esl.api(
            f"uuid_record "
            f"{call_uuid} "
            f"start "
            f"{recording_remote}"
        )

        print(
            "uuid_record START:",
            start_reply,
        )

        wait_start = (
            time.perf_counter()
        )

        while not recording_local.exists():

            if (
                time.perf_counter()
                - wait_start
                > 3
            ):
                raise RuntimeError(
                    "RAW kayit dosyasi "
                    "Windows tarafinda gorunmedi."
                )

            time.sleep(0.02)

        print(
            "Canli RAW dosya gorundu:"
        )

        print(
            recording_local
        )

        # ====================================================
        # VAD
        # ====================================================

        turn_time = (
            wait_for_customer_turn_end(
                recording_local
            )
        )

        # ====================================================
        # STOP
        # ====================================================

        stop_reply = esl.api(
            f"uuid_record "
            f"{call_uuid} "
            f"stop "
            f"{recording_remote}"
        )

        print()
        print(
            "uuid_record STOP:",
            stop_reply,
        )

        time.sleep(0.20)

        print()
        print("=" * 60)
        print("RAW VAD TEST TAMAMLANDI")
        print("=" * 60)

        print(
            f"Tur suresi: "
            f"{turn_time:.2f} sn"
        )

        print(
            f"RAW boyutu: "
            f"{recording_local.stat().st_size} byte"
        )

        esl.api(
            f"uuid_kill "
            f"{call_uuid} "
            "NORMAL_CLEARING"
        )

    except Exception:

        try:
            esl.api(
                f"uuid_record "
                f"{call_uuid} "
                f"stop "
                f"{recording_remote}"
            )
        except Exception:
            pass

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