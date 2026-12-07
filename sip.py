"""Minimal FreeSWITCH ESL client (no modesl dependency).

Usage:
    call = EventSocket(host, port, password)
    call.connect()
    reply = call.api("status")

Socket is blocking; one thread per connection.
`ponytail: this exists` — single command/response pair at a time, no events loop.
"""
from __future__ import annotations

import socket


class ESLResponse:
    def __init__(self, headers: dict[str, str], body: str) -> None:
        self.headers = headers
        self.body = body

    @property
    def ok(self) -> bool:
        return (
            self.headers.get("Content-Type") == "command/reply"
            and self.headers.get("Reply-Text", "").startswith("+OK")
        )


class EventSocket:
    def __init__(self, host: str, port: int = 8021, password: str = "Clue!") -> None:
        self.host = host
        self.port = port
        self.password = password
        self.sock: socket.socket | None = None

    def connect(self) -> None:
        self.sock = socket.create_connection((self.host, self.port), timeout=10)
        self._recv_reply()  # /event/plain welcome
        reply = self.command("auth %s" % self.password)
        if not reply.ok:
            raise ConnectionError(reply.body)
        self.command("events json ALL")

    def close(self) -> None:
        if self.sock:
            self.sock.close()
            self.sock = None

    def command(self, cmd: str) -> ClientResponse:
        if not self.sock:
            raise ConnectionError("not connected")
        self.sock.sendall((cmd + "\n\n").encode())
        return self._read_reply()

    def api(self, cmd: str) -> str:
        return self.command("api %s" % cmd).body

    def _read_headers(self) -> dict[str, str]:
        buf = b""
        while b"\n\n" not in buf:
            chunk = self.sock.recv(4096)
            if not chunk:
                raise ConnectionError("connection closed by server")
            buf += chunk
        head, rest = buf.split(b"\n\n", 1)
        return dict(line.decode().split(": ", 1) for line in rest.split(b"\n") if line)

    def _read_reply(self) -> ClientResponse:
        headers = self._read_headers()
        body = ""
        if "Content-Length" in headers:
            n = int(headers["Content-Length"])
            body = self._read_n(n)
        return ClientResponse(headers, body)

    def _read_n(self, n: int) -> str:
        chunks = []
        got = 0
        while got < n:
            chunk = self.sock.recv(min(4096, n - got))
            if not chunk:
                raise ConnectionError("connection closed while reading body")
            chunks.append(chunk)
            got += len(chunk)
        return b"".join(chunks).decode()


if __name__ == "__main__":
    es = EventSocket("127.0.0.1", 8021, "Clue!")
    es.connect()
    print(es.api("status"))
    es.close()