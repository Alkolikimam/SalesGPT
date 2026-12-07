import json
import socket
import time
import uuid


# ============================================================
# CONFIG
# ============================================================

ESL_HOST = "127.0.0.1"
ESL_PORT = 8021
ESL_PASSWORD = __import__("os").environ["ESL_PASSWORD"]

GATEWAY_NAME = "provider"

RECORDINGS_DIR = "/recordings"

# Çağrı cevaplandıktan sonra bu kadar açık kalır.
TEST_SECONDS = 15


# ============================================================
# ESL CLIENT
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
                f"Beklenmeyen ESL ilk mesaji: {initial}"
            )

        self.send_raw(
            f"auth {ESL_PASSWORD}\n\n"
        )

        auth = self.read_message()

        reply = auth.get(
            "reply-text",
            "",
        )

        if not reply.startswith("+OK"):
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

            chunk = self.sock.recv(
                65535
            )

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

        decoded = raw_headers.decode(
            "utf-8",
            errors="replace",
        )

        for line in decoded.splitlines():

            if ": " not in line:
                continue

            key, value = line.split(
                ": ",
                1,
            )

            headers[
                key.lower()
            ] = value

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

    started = time.time()
    last_state = None

    while time.time() - started < timeout:

        raw = esl.api(
            "show channels as json"
        )

        try:
            data = json.loads(raw)

        except Exception:
            time.sleep(0.25)
            continue

        for row in data.get(
            "rows",
            [],
        ):

            if row.get("uuid") != call_uuid:
                continue

            state = row.get(
                "callstate",
                "",
            )

            if state != last_state:

                print(
                    f"Callstate: {state}"
                )

                last_state = state

            if state == "ACTIVE":
                return True

        time.sleep(0.25)

    return False


# ============================================================
# RTP STATS
# ============================================================

def get_var(
    esl,
    call_uuid,
    name,
):

    result = esl.api(
        f"uuid_getvar "
        f"{call_uuid} "
        f"{name}"
    )

    if result.startswith("-ERR"):
        return "ERR"

    if result == "_undef_":
        return "UNDEF"

    return result


def print_rtp_stats(
    esl,
    call_uuid,
    title,
):

    # RTP istatistiklerini mevcut channel variables'a snapshot et.
    execute_reply = esl.api(
        f"uuid_execute "
        f"{call_uuid} "
        f"set_media_stats"
    )

    time.sleep(0.10)

    variables = [
        "rtp_audio_in_packet_count",
        "rtp_audio_in_media_packet_count",
        "rtp_audio_in_raw_bytes",
        "rtp_audio_in_media_bytes",
        "rtp_audio_in_skip_packet_count",
        "rtp_audio_in_jitter_packet_count",
        "rtp_audio_out_packet_count",
        "rtp_audio_out_raw_bytes",
        "rtp_audio_out_media_bytes",
        "rtp_use_codec_string",
        "remote_media_ip",
        "remote_media_port",
        "local_media_ip",
        "local_media_port",
    ]

    print()
    print("=" * 70)
    print(title)
    print("=" * 70)

    print(
        "set_media_stats:",
        execute_reply,
    )

    for name in variables:

        value = get_var(
            esl,
            call_uuid,
            name,
        )

        print(
            f"{name}: {value}"
        )

    print("=" * 70)
    print()


# ============================================================
# MAIN
# ============================================================

def main():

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

    recording_remote = (
        f"{RECORDINGS_DIR}/"
        f"customer_{call_uuid}.wav"
    )

    esl = ESLClient()

    try:

        esl.connect()

        print()
        print(
            "Arama baslatiliyor..."
        )

        originate = (
            "{"
            f"origination_uuid={call_uuid},"
            "ignore_early_media=true,"
            "originate_timeout=40,"
            "bypass_media=false,"
            "proxy_media=false"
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

        print()
        print(
            "Telefonun acilmasi bekleniyor..."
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
        print(
            "TELEFON ACILDI."
        )

        # ====================================================
        # INITIAL RTP STATS
        # ====================================================

        print_rtp_stats(
            esl,
            call_uuid,
            "RTP - CAGRI BASLANGICI",
        )

        # ====================================================
        # STEREO RECORDING
        # ====================================================

        esl.api(
            f"uuid_setvar "
            f"{call_uuid} "
            f"RECORD_STEREO true"
        )

        esl.api(
            f"uuid_setvar "
            f"{call_uuid} "
            f"record_sample_rate 8000"
        )

        print(
            "Kayit baslatiliyor..."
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

        print()
        print("=" * 70)
        print("SIMDI TELEFONDA 5-10 SANIYE KONUS")
        print("=" * 70)
        print()

        # ====================================================
        # CALL OPEN
        # ====================================================

        for elapsed in range(
            1,
            TEST_SECONDS + 1,
        ):

            time.sleep(1)

            print(
                f"\rCagri acik: "
                f"{elapsed:2d}/{TEST_SECONDS} sn",
                end="",
                flush=True,
            )

            # 5. saniyede ara snapshot
            if elapsed == 5:

                print()

                print_rtp_stats(
                    esl,
                    call_uuid,
                    "RTP - 5. SANIYE",
                )

        print()

        # ====================================================
        # FINAL RTP STATS
        # ====================================================

        print_rtp_stats(
            esl,
            call_uuid,
            "RTP - CAGRI SONU",
        )

        # ====================================================
        # STOP RECORDING
        # ====================================================

        stop_reply = esl.api(
            f"uuid_record "
            f"{call_uuid} "
            f"stop "
            f"{recording_remote}"
        )

        print(
            "uuid_record STOP:",
            stop_reply,
        )

        # ====================================================
        # HANGUP
        # ====================================================

        print()
        print(
            "Cagri kapatiliyor..."
        )

        esl.api(
            f"uuid_kill "
            f"{call_uuid} "
            "NORMAL_CLEARING"
        )

        print()
        print(
            "TEST TAMAMLANDI."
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