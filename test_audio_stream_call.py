import socket
import time
import uuid


# ============================================================
# AYARLAR
# ============================================================

ESL_HOST = "127.0.0.1"
ESL_PORT = 8021
ESL_PASSWORD = __import__("os").environ["ESL_PASSWORD"]

GATEWAY_NAME = "provider"

WEBSOCKET_URL = "ws://192.168.65.254:8766/"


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

        msg = self.read_message()

        return msg.get(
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
# CAGRI CEVAPLANDI MI?
# ============================================================

def wait_until_answered(
    esl,
    call_uuid,
    timeout=45,
):

    start = time.time()

    last_state = None

    while time.time() - start < timeout:

        dump = esl.api(
            f"uuid_dump {call_uuid}"
        )

        # UUID henuz kanalda oluşmamış olabilir
        if (
            not dump
            or "-ERR" in dump
        ):
            time.sleep(0.20)
            continue

        state = "UNKNOWN"

        for line in dump.splitlines():

            if line.startswith(
                "Channel-Call-State:"
            ):
                state = line.split(
                    ":",
                    1,
                )[1].strip()

                break

        if state != last_state:

            print(
                f"Callstate: {state}"
            )

            last_state = state

        if state == "ACTIVE":

            return True

        time.sleep(0.20)

    return False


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

        print()
        print(
            "Telefonun acilmasi bekleniyor..."
        )

        answered = wait_until_answered(
            esl,
            call_uuid,
            timeout=45,
        )

        if not answered:

            raise RuntimeError(
                "Telefon acildi olarak algilanmadi."
            )

        print()
        print(
            "TELEFON ACILDI."
        )

        # ====================================================
        # AUDIO STREAM START
        # ====================================================

        print()
        print(
            "CANLI AUDIO STREAM BASLATILIYOR..."
        )

        command = (
            f"uuid_audio_stream "
            f"{call_uuid} "
            f"start "
            f"{WEBSOCKET_URL} "
            f"mono 8k"
        )

        reply = esl.api(
            command
        )

        print()
        print(
            "uuid_audio_stream:",
            reply,
        )

        if (
            "-ERR" in reply
            or "error" in reply.lower()
        ):

            raise RuntimeError(
                f"Audio stream baslatilamadi: "
                f"{reply}"
            )

        print()
        print(
            "STREAM KOMUTU GONDERILDI."
        )

        print()
        print(
            "Simdi telefonda konus."
        )

        print(
            "Ikinci CMD penceresinde "
            "WebSocket baglantisi ve RMS "
            "akmasi gerekiyor."
        )

        # ====================================================
        # 20 SN TEST
        # ====================================================

        for remaining in range(
            20,
            0,
            -1,
        ):

            print(
                f"\rTest devam ediyor: "
                f"{remaining:2d} sn",
                end="",
                flush=True,
            )

            time.sleep(1)

        print()

        # ====================================================
        # STREAM STOP
        # ====================================================

        print()
        print(
            "Audio stream durduruluyor..."
        )

        stop_reply = esl.api(
            f"uuid_audio_stream "
            f"{call_uuid} stop"
        )

        print(
            "STOP:",
            stop_reply,
        )

        # ====================================================
        # HANGUP
        # ====================================================

        esl.api(
            f"uuid_kill "
            f"{call_uuid} "
            "NORMAL_CLEARING"
        )

        print()
        print(
            "Cagri kapatildi."
        )

    except Exception as exc:

        print()
        print()
        print(
            "HATA:",
            exc,
        )

        try:

            esl.api(
                f"uuid_audio_stream "
                f"{call_uuid} stop"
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