import json
import socket
import subprocess
import sys
import time
import uuid
import wave
from pathlib import Path


ESL_HOST = "127.0.0.1"
ESL_PORT = 8021
ESL_PASSWORD = __import__("os").environ["ESL_PASSWORD"]

OPENING_FILE = "/tmp/001_opening.wav"

# Opening bittikten sonra müşterinin konuşması için kayıt süresi
RECORD_SECONDS = 8

PROJECT_DIR = Path(__file__).resolve().parent

LOCAL_RECORD_DIR = (
    PROJECT_DIR
    / "voice_output"
    / "inbound"
)

LOCAL_RECORD_DIR.mkdir(
    parents=True,
    exist_ok=True
)


# =========================================================
# ESL
# =========================================================

def recv_message(sock):
    data = b""

    while b"\n\n" not in data:
        chunk = sock.recv(4096)

        if not chunk:
            break

        data += chunk

    header_raw, _, rest = data.partition(
        b"\n\n"
    )

    headers = {}

    for line in header_raw.decode(
        "utf-8",
        errors="ignore"
    ).splitlines():

        if ":" in line:
            key, value = line.split(":", 1)

            headers[
                key.strip().lower()
            ] = value.strip()

    content_length = int(
        headers.get(
            "content-length",
            "0"
        )
    )

    while len(rest) < content_length:

        chunk = sock.recv(4096)

        if not chunk:
            break

        rest += chunk

    body = rest[:content_length]

    return headers, body


def send_command(sock, command):
    sock.sendall(
        (
            command
            + "\n\n"
        ).encode("utf-8")
    )

    return recv_message(sock)


def api(sock, command):
    headers, body = send_command(
        sock,
        f"api {command}"
    )

    return body.decode(
        "utf-8",
        errors="ignore"
    ).strip()


def bgapi(sock, command):
    headers, body = send_command(
        sock,
        f"bgapi {command}"
    )

    reply = headers.get(
        "reply-text",
        ""
    )

    return reply


def connect_esl():

    print("FreeSWITCH ESL baglantisi kuruluyor...")

    sock = socket.create_connection(
        (
            ESL_HOST,
            ESL_PORT
        ),
        timeout=10
    )

    headers, body = recv_message(sock)

    if (
        headers.get("content-type")
        != "auth/request"
    ):
        raise RuntimeError(
            f"auth/request gelmedi: {headers}"
        )

    headers, body = send_command(
        sock,
        f"auth {ESL_PASSWORD}"
    )

    reply = headers.get(
        "reply-text",
        ""
    )

    if "+OK accepted" not in reply:
        raise RuntimeError(
            f"ESL AUTH basarisiz: {reply}"
        )

    print("ESL BAGLANDI")

    return sock


# =========================================================
# OPENING SÜRESİ
# =========================================================

def get_opening_duration():

    path = (
        PROJECT_DIR
        / "voice_output"
        / "fixed"
        / "001_opening.wav"
    )

    try:

        with wave.open(
            str(path),
            "rb"
        ) as wav_file:

            frames = wav_file.getnframes()
            rate = wav_file.getframerate()

            return frames / float(rate)

    except Exception as exc:

        print(
            "Opening suresi okunamadi:",
            exc
        )

        return 7.0


# =========================================================
# ÇAĞRININ ACTIVE OLMASINI BEKLE
# =========================================================

def wait_until_active(
    sock,
    call_uuid,
    timeout=45
):

    print()
    print(
        "Telefonun cevaplanmasi bekleniyor..."
    )

    start = time.time()

    while (
        time.time() - start
        < timeout
    ):

        raw = api(
            sock,
            "show channels as json"
        )

        try:
            data = json.loads(raw)
        except Exception:
            time.sleep(0.25)
            continue

        rows = data.get(
            "rows",
            []
        )

        for channel in rows:

            if (
                channel.get("uuid")
                == call_uuid
            ):

                callstate = (
                    channel
                    .get(
                        "callstate",
                        ""
                    )
                    .upper()
                )

                application = (
                    channel
                    .get(
                        "application",
                        ""
                    )
                    .lower()
                )

                print(
                    f"\rDurum: {callstate:<12}",
                    end="",
                    flush=True
                )

                if (
                    callstate == "ACTIVE"
                    and
                    application == "park"
                ):
                    print()
                    print(
                        "MUSTERI TELEFONU ACTI."
                    )

                    return True

        time.sleep(0.25)

    print()

    return False


# =========================================================
# DOSYA KOPYALAMA
# =========================================================

def copy_from_freeswitch(
    remote_file,
    local_file
):

    subprocess.run(
        [
            "docker",
            "cp",
            f"freeswitch:{remote_file}",
            str(local_file)
        ],
        check=True
    )


# =========================================================
# ANA TEST
# =========================================================

def main():

    if len(sys.argv) != 2:

        print()
        print(
            "Kullanim:"
        )

        print(
            "python test_outbound_listen.py 905XXXXXXXXX"
        )

        print()

        sys.exit(1)

    phone_number = (
        sys.argv[1]
        .strip()
    )

    if not phone_number.isdigit():
        raise RuntimeError(
            "Telefon numarasi sadece rakam olmali."
        )

    call_uuid = str(
        uuid.uuid4()
    )

    remote_record = (
        f"/tmp/customer_{call_uuid}.wav"
    )

    local_record = (
        LOCAL_RECORD_DIR
        / f"customer_{call_uuid}.wav"
    )

    print()
    print(
        "=================================="
    )
    print(
        "HANDE - OUTBOUND LISTEN TEST"
    )
    print(
        "=================================="
    )

    print(
        "Call UUID:",
        call_uuid
    )

    print(
        "Numara:",
        phone_number
    )

    print()

    sock = connect_esl()

    # -----------------------------------------------------
    # ARAMAYI BAŞLAT
    # -----------------------------------------------------

    originate = (
        "originate "
        f"{{origination_uuid={call_uuid},"
        "ignore_early_media=true,"
        "originate_timeout=40}"
        f"sofia/gateway/provider/{phone_number} "
        "&park()"
    )

    print()
    print(
        "Arama baslatiliyor..."
    )

    result = bgapi(
        sock,
        originate
    )

    print(
        "Originate:",
        result
    )

    # -----------------------------------------------------
    # ANSWER BEKLE
    # -----------------------------------------------------

    answered = wait_until_active(
        sock,
        call_uuid,
        timeout=45
    )

    if not answered:

        try:
            api(
                sock,
                f"uuid_kill {call_uuid}"
            )
        except Exception:
            pass

        sock.close()

        raise RuntimeError(
            "Telefon cevaplanmadi veya cagri basarisiz."
        )

    # -----------------------------------------------------
    # HANDE OPENING
    # -----------------------------------------------------

    print()
    print(
        "Hande opening baslatiliyor..."
    )

    playback_result = api(
        sock,
        (
            f"uuid_broadcast "
            f"{call_uuid} "
            f"{OPENING_FILE} "
            "aleg"
        )
    )

    print(
        "Playback:",
        playback_result
    )

    opening_duration = (
        get_opening_duration()
    )

    print(
        f"Opening: "
        f"{opening_duration:.2f} saniye"
    )

    # Playback'in bitmesini bekle
    time.sleep(
        opening_duration
        + 0.15
    )

    # -----------------------------------------------------
    # MÜŞTERİ KAYDI
    # -----------------------------------------------------

    exists = api(
        sock,
        f"uuid_exists {call_uuid}"
    )

    if exists.lower() != "true":

        sock.close()

        raise RuntimeError(
            "Opening sonrasi cagri kapandi."
        )

    print()
    print(
        "=================================="
    )
    print(
        "SIMDI MUSTERI KONUSSUN"
    )
    print(
        "=================================="
    )

    print(
        f"{RECORD_SECONDS} saniye kaydedilecek."
    )

    print()

    record_result = api(
        sock,
        (
            f"uuid_record "
            f"{call_uuid} "
            f"start "
            f"{remote_record}"
        )
    )

    print(
        "Record START:",
        record_result
    )

    time.sleep(
        RECORD_SECONDS
    )

    stop_result = api(
        sock,
        (
            f"uuid_record "
            f"{call_uuid} "
            f"stop "
            f"{remote_record}"
        )
    )

    print(
        "Record STOP:",
        stop_result
    )

    # -----------------------------------------------------
    # TEST İÇİN ÇAĞRIYI KAPAT
    # -----------------------------------------------------

    print()
    print(
        "Test tamamlandi, cagri kapatiliyor..."
    )

    api(
        sock,
        (
            f"uuid_kill "
            f"{call_uuid} "
            "NORMAL_CLEARING"
        )
    )

    sock.close()

    time.sleep(1)

    # -----------------------------------------------------
    # WINDOWS'A KOPYALA
    # -----------------------------------------------------

    print()
    print(
        "Musteri sesi bilgisayara aliniyor..."
    )

    copy_from_freeswitch(
        remote_record,
        local_record
    )

    print()
    print(
        "=================================="
    )
    print(
        "KAYIT BASARILI"
    )
    print(
        "=================================="
    )

    print()
    print(
        local_record
    )

    print()


if __name__ == "__main__":
    main()