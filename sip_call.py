"""Place one outbound call through the provider and play TTS into it.

Flow (caller side of the bridge):
    originate sofia/gateway/provider/NUMBER -> channel UUID returned.
    Replies (synthesized wav files) are pushed with uuid_playback.

Env: SIP_USERNAME, CALL_NUMBER, ESL_PASSWORD, ESL_HOST (default 127.0.0.1),
ESL_PORT (default 8021).
"""
from __future__ import annotations

import os
import sys

from sip import EventSocket


def originate(es: EventSocket, number: str) -> str:
    cmd = f"originate sofia/gateway/provider/{number} 'null' 45"
    body = es.api(cmd)
    uuid = body.split(" ", 1)[0] if body else ""
    if not uuid or uuid.startswith("-ERR"):
        raise RuntimeError(f"originate failed: {body}")
    return uuid


def send_play(es: EventSocket, call_uuid: str, wav_path: str) -> None:
    es.api(f"uuid_playback {call_uuid} {wav_path}")


def main() -> None:
    host = os.getenv("ESL_HOST", "127.0.0.1")
    port = int(os.getenv("ESL_PORT", "8021"))
    password = os.getenv("ESL_PASSWORD", "Clue!")
    number = os.environ["CALL_NUMBER"]
    wav = os.getenv("TTS_WAV", "")

    es = EventSocket(host, port, password)
    es.connect()
    uuid = originate(es, number)
    print(f"call up: {uuid}", file=sys.stderr)

    try:
        if wav:
            send_play(es, uuid, wav)
        while True:
            line = input().strip()
            if line.lower() in ("q", "quit"):
                break
    finally:
        es.api(f"uuid_kill {uuid}")
        es.close()


if __name__ == "__main__":
    main()