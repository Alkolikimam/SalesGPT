import socket

ESL_HOST = "127.0.0.1"
ESL_PORT = 8021
ESL_PASSWORD = __import__("os").environ["ESL_PASSWORD"]


def recv_message(sock):
    data = b""

    while b"\n\n" not in data:
        chunk = sock.recv(4096)

        if not chunk:
            break

        data += chunk

    header_raw, _, rest = data.partition(b"\n\n")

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


def main():

    print(
        "FreeSWITCH ESL baglantisi kuruluyor..."
    )

    sock = socket.create_connection(
        (
            ESL_HOST,
            ESL_PORT,
        ),
        timeout=10,
    )

    # -----------------------------------------------------
    # AUTH REQUEST
    # -----------------------------------------------------

    headers, body = recv_message(sock)

    print("Ilk cevap:")
    print(headers)

    if (
        headers.get("content-type")
        != "auth/request"
    ):
        raise RuntimeError(
            "FreeSWITCH auth/request gondermedi."
        )

    # -----------------------------------------------------
    # AUTH
    # -----------------------------------------------------

    print()
    print(
        "Authentication yapiliyor..."
    )

    headers, body = send_command(
        sock,
        f"auth {ESL_PASSWORD}",
    )

    print("AUTH headers:")
    print(headers)

    print("AUTH body:")
    print(
        body.decode(
            "utf-8",
            errors="ignore",
        )
    )

    reply_text = headers.get(
        "reply-text",
        "",
    )

    if (
        "+OK accepted"
        not in reply_text
        and
        "+OK accepted"
        not in body.decode(
            "utf-8",
            errors="ignore",
        )
    ):
        raise RuntimeError(
            "FreeSWITCH ESL sifresi kabul edilmedi. "
            f"Reply-Text={reply_text!r}"
        )

    print()
    print(
        "AUTH BASARILI"
    )

    # -----------------------------------------------------
    # STATUS
    # -----------------------------------------------------

    print()
    print(
        "STATUS sorgulaniyor..."
    )

    headers, body = send_command(
        sock,
        "api status",
    )

    print("STATUS headers:")
    print(headers)

    print()
    print("STATUS:")

    print(
        body.decode(
            "utf-8",
            errors="ignore",
        )
    )

    sock.close()

    print()
    print(
        "=============================="
    )
    print(
        "ESL TEST BASARILI"
    )
    print(
        "=============================="
    )


if __name__ == "__main__":
    main()