import asyncio
import math
import struct
import time

import websockets


HOST = "0.0.0.0"
PORT = 8766


def rms_l16_big_endian(data: bytes) -> int:

    if len(data) < 2:
        return 0

    if len(data) % 2:
        data = data[:-1]

    count = len(data) // 2

    # L16 = signed 16-bit PCM, NETWORK BYTE ORDER = BIG ENDIAN
    samples = struct.unpack(
        ">" + ("h" * count),
        data,
    )

    if not samples:
        return 0

    total = 0

    for sample in samples:
        total += sample * sample

    return int(
        math.sqrt(
            total / len(samples)
        )
    )


async def handler(websocket):

    print()
    print("=" * 70)
    print("FREESWITCH WEBSOCKET BAGLANDI")
    print("=" * 70)
    print()

    started = time.perf_counter()

    packets = 0
    total_bytes = 0
    max_rms = 0

    try:

        async for message in websocket:

            if isinstance(message, str):

                print(
                    f"\nTEXT: {message}"
                )

                continue

            packets += 1
            total_bytes += len(message)

            rms = rms_l16_big_endian(
                message
            )

            max_rms = max(
                max_rms,
                rms,
            )

            elapsed = (
                time.perf_counter()
                - started
            )

            print(
                (
                    f"\rSure: {elapsed:6.2f} sn | "
                    f"Pkt: {packets:5d} | "
                    f"Frame: {len(message):4d} | "
                    f"RMS: {rms:6d} | "
                    f"Max: {max_rms:6d}"
                ),
                end="",
                flush=True,
            )

    except websockets.ConnectionClosed:
        pass

    finally:

        print()
        print()
        print("=" * 70)
        print("WEBSOCKET KAPANDI")
        print("=" * 70)

        print(
            f"Toplam packet: {packets}"
        )

        print(
            f"Toplam byte: {total_bytes}"
        )

        print(
            f"Max RMS: {max_rms}"
        )


async def main():

    print("=" * 70)
    print("SALESGPT L16 CUSTOMER AUDIO BRIDGE")
    print("=" * 70)

    print()
    print(
        "L16 decoder: BIG-ENDIAN / NETWORK BYTE ORDER"
    )

    print()
    print(
        "WebSocket: ws://0.0.0.0:8766"
    )

    print()
    print(
        "Musteri audio stream'i bekleniyor..."
    )

    async with websockets.serve(
        handler,
        HOST,
        PORT,
        max_size=None,
    ):

        await asyncio.Future()


if __name__ == "__main__":
    asyncio.run(main())