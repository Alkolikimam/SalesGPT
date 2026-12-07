import socket
import time

ESL_HOST = "127.0.0.1"
ESL_PORT = 8021
ESL_PASSWORD = __import__("os").environ["ESL_PASSWORD"]

PHONE_NUMBER = "905064301665"

OPENING_FILE = "/tmp/001_opening.wav"


def recv_message(sock):
    data = b""

    while b"\n\n" not in data:
        chunk = sock.recv(4096)
        if not chunk:
            break
        data += chunk

    header_raw, _, rest = data.partition(b"\n\n")

    headers = {}

    for line in header_raw.decode("utf-8", errors="ignore").splitlines():
        if ":" in line:
            key, value = line.split(":", 1)
            headers[key.strip().lower()] = value.strip()

    content_length = int(headers.get("content-length", "0"))

    while len(rest) < content_length:
        chunk = sock.recv(4096)
        if not chunk:
            break
        rest += chunk

    body = rest[:content_length]

    return headers, body


def send_command(sock, command):
    sock.sendall((command + "\n\n").encode("utf-8"))
    return recv_message(sock)


def connect_esl():
    sock = socket.create_connection(
        (ESL_HOST, ESL_PORT),
        timeout=10,
    )

    headers, body = recv_message(sock)

    if headers.get("content-type") != "auth/request":
        raise RuntimeError(
            f"Auth request gelmedi: {headers}"
        )

    headers, body = send_command(
        sock,
        f"auth {ESL_PASSWORD}",
    )

    reply_text = headers.get("reply-text", "")

    if "+OK accepted" not in reply_text:
        raise RuntimeError(
            f"ESL auth basarisiz: {reply_text}"
        )

    return sock


def main():
    print("FreeSWITCH ESL baglantisi kuruluyor...")

    sock = connect_esl()

    print("ESL BAGLANDI")
    print()
    print("Arama baslatiliyor...")
    print("Numara:", PHONE_NUMBER)

    command = (
        "api originate "
        f"{{ignore_early_media=true}}"
        f"sofia/gateway/provider/{PHONE_NUMBER} "
        f"&playback({OPENING_FILE})"
    )

    headers, body = send_command(
        sock,
        command,
    )

    print()
    print("FreeSWITCH cevabi:")
    print(
        body.decode(
            "utf-8",
            errors="ignore",
        )
    )

    sock.close()

    print()
    print("Komut tamamlandi.")


if __name__ == "__main__":
    main()