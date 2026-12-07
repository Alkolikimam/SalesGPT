import math
import os
import struct
import threading
import time
from pathlib import Path


RECORDINGS_DIR = Path(
    os.environ.get(
        "RECORDINGS_DIR",
        "/recordings",
    )
)

FRAME_MS = 20
CHECK_INTERVAL = 0.02

# Başlangıç eşiği.
# İki kanal ayrı ölçülecek.
SPEECH_RMS_THRESHOLD = 12

MIN_SPEECH_MS = 100
END_SILENCE_MS = 700

NO_SPEECH_TIMEOUT = 20.0
MAX_TURN_SECONDS = 30.0


def rms_samples(samples):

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


def read_wav_info(path):

    try:
        with path.open("rb") as f:
            raw = f.read(4096)
    except Exception:
        return None

    if len(raw) < 44:
        return None

    if raw[:4] != b"RIFF":
        return None

    if raw[8:12] != b"WAVE":
        return None

    offset = 12

    audio_format = None
    channels = None
    sample_rate = None
    bits_per_sample = None
    data_offset = None

    while offset + 8 <= len(raw):

        chunk_id = raw[
            offset:
            offset + 4
        ]

        chunk_size = struct.unpack_from(
            "<I",
            raw,
            offset + 4,
        )[0]

        chunk_data = offset + 8

        if chunk_id == b"fmt ":

            if chunk_data + 16 <= len(raw):

                (
                    audio_format,
                    channels,
                    sample_rate,
                    _byte_rate,
                    _block_align,
                    bits_per_sample,
                ) = struct.unpack_from(
                    "<HHIIHH",
                    raw,
                    chunk_data,
                )

        elif chunk_id == b"data":

            data_offset = chunk_data
            break

        offset = (
            chunk_data
            + chunk_size
        )

        if chunk_size % 2:
            offset += 1

    if (
        audio_format != 1
        or channels is None
        or sample_rate is None
        or bits_per_sample is None
        or data_offset is None
    ):
        return None

    sample_width = (
        bits_per_sample // 8
    )

    frame_bytes = int(
        sample_rate
        * (FRAME_MS / 1000.0)
        * channels
        * sample_width
    )

    return {
        "channels": channels,
        "sample_rate": sample_rate,
        "bits_per_sample": bits_per_sample,
        "sample_width": sample_width,
        "data_offset": data_offset,
        "frame_bytes": frame_bytes,
    }


def get_channel_rms(
    frame,
    channels,
):

    sample_count = (
        len(frame) // 2
    )

    if sample_count <= 0:
        return 0, 0

    samples = struct.unpack(
        "<" + ("h" * sample_count),
        frame,
    )

    if channels == 1:

        value = rms_samples(
            samples
        )

        return value, 0

    if channels == 2:

        left = samples[0::2]
        right = samples[1::2]

        return (
            rms_samples(left),
            rms_samples(right),
        )

    return 0, 0


def monitor_call(path):

    print()
    print("=" * 72)
    print("YENI CANLI CAGRI")
    print(path.name)
    print("=" * 72)

    info = None

    start_wait = time.perf_counter()

    while info is None:

        info = read_wav_info(
            path
        )

        if info:
            break

        if (
            time.perf_counter()
            - start_wait
            > 5
        ):

            print(
                "WAV header okunamadi."
            )

            return

        time.sleep(0.02)

    print(
        f"Format: "
        f"{info['sample_rate']} Hz | "
        f"{info['channels']} kanal | "
        f"{info['bits_per_sample']} bit"
    )

    print(
        f"Frame: "
        f"{FRAME_MS} ms / "
        f"{info['frame_bytes']} byte"
    )

    if info["channels"] == 2:

        print(
            "STEREO ALGILANDI: "
            "LEFT ve RIGHT ayri analiz edilecek."
        )

    else:

        print(
            "UYARI: Kayit stereo degil."
        )

    print()

    processed = 0
    pending = b""

    speech_started = False
    speech_ms = 0
    silence_ms = 0

    max_left = 0
    max_right = 0

    selected_channel = None

    frame_count = 0

    started_at = (
        time.perf_counter()
    )

    speech_started_at = None

    while True:

        try:

            file_size = (
                path.stat().st_size
            )

        except FileNotFoundError:

            time.sleep(
                CHECK_INTERVAL
            )

            continue

        available = (
            file_size
            - info["data_offset"]
        )

        if available < 0:
            available = 0

        if available > processed:

            amount = (
                available
                - processed
            )

            try:

                with path.open("rb") as f:

                    f.seek(
                        info["data_offset"]
                        + processed
                    )

                    chunk = f.read(
                        amount
                    )

            except Exception:

                time.sleep(
                    CHECK_INTERVAL
                )

                continue

            if chunk:

                processed += len(chunk)
                pending += chunk

        frame_bytes = (
            info["frame_bytes"]
        )

        while (
            len(pending)
            >= frame_bytes
        ):

            frame = pending[
                :frame_bytes
            ]

            pending = pending[
                frame_bytes:
            ]

            frame_count += 1

            left_rms, right_rms = (
                get_channel_rms(
                    frame,
                    info["channels"],
                )
            )

            max_left = max(
                max_left,
                left_rms,
            )

            max_right = max(
                max_right,
                right_rms,
            )

            # =================================================
            # OTOMATIK KANAL SECIMI
            # =================================================

            if info["channels"] == 1:

                current_rms = left_rms

            else:

                # Müşteri hangi yöndeyse
                # o frame'de daha yüksek enerji verecek.
                current_rms = max(
                    left_rms,
                    right_rms,
                )

                # Konuşma görülünce hangi kanalın
                # baskın olduğunu sabitle.
                if (
                    selected_channel is None
                    and
                    current_rms
                    >= SPEECH_RMS_THRESHOLD
                ):

                    if left_rms >= right_rms:
                        selected_channel = "LEFT"
                    else:
                        selected_channel = "RIGHT"

                    print()
                    print(
                        f">>> MUSTERI KANALI: "
                        f"{selected_channel}"
                    )

                if (
                    selected_channel
                    == "LEFT"
                ):

                    current_rms = (
                        left_rms
                    )

                elif (
                    selected_channel
                    == "RIGHT"
                ):

                    current_rms = (
                        right_rms
                    )

            # =================================================
            # SPEECH
            # =================================================

            if (
                current_rms
                >= SPEECH_RMS_THRESHOLD
            ):

                speech_ms += FRAME_MS
                silence_ms = 0

                if (
                    not speech_started
                    and
                    speech_ms
                    >= MIN_SPEECH_MS
                ):

                    speech_started = True

                    speech_started_at = (
                        time.perf_counter()
                    )

                    print()
                    print(
                        ">>> KONUSMA BASLADI"
                    )

                    print(
                        f"LEFT RMS: "
                        f"{left_rms}"
                    )

                    print(
                        f"RIGHT RMS: "
                        f"{right_rms}"
                    )

            # =================================================
            # SILENCE
            # =================================================

            else:

                if not speech_started:

                    speech_ms = 0

                else:

                    silence_ms += FRAME_MS

                    if (
                        silence_ms
                        >= END_SILENCE_MS
                    ):

                        print()
                        print()

                        print(
                            ">>> KONUSMA SONU ALGILANDI"
                        )

                        print(
                            f"Musteri kanali: "
                            f"{selected_channel}"
                        )

                        print(
                            f"Sessizlik: "
                            f"{silence_ms} ms"
                        )

                        print(
                            f"Max LEFT RMS: "
                            f"{max_left}"
                        )

                        print(
                            f"Max RIGHT RMS: "
                            f"{max_right}"
                        )

                        print(
                            f"Frame: "
                            f"{frame_count}"
                        )

                        print(
                            "=" * 72
                        )

                        return

            # Her 0.5 saniyede bir
            if (
                frame_count % 25
                == 0
            ):

                print(
                    (
                        f"\rFrame: "
                        f"{frame_count:5d} | "
                        f"L: {left_rms:5d} | "
                        f"R: {right_rms:5d} | "
                        f"MaxL: {max_left:5d} | "
                        f"MaxR: {max_right:5d} | "
                        f"Channel: "
                        f"{selected_channel} | "
                        f"Speech: "
                        f"{speech_started}"
                    ),
                    end="",
                    flush=True,
                )

        if (
            not speech_started
            and
            time.perf_counter()
            - started_at
            >= NO_SPEECH_TIMEOUT
        ):

            print()
            print()

            print(
                ">>> MUSTERI KONUSMADI / TIMEOUT"
            )

            print(
                f"Max LEFT RMS: "
                f"{max_left}"
            )

            print(
                f"Max RIGHT RMS: "
                f"{max_right}"
            )

            print(
                "=" * 72
            )

            return

        if (
            speech_started
            and
            speech_started_at
            is not None
            and
            time.perf_counter()
            - speech_started_at
            >= MAX_TURN_SECONDS
        ):

            print()
            print()

            print(
                ">>> MAXIMUM TURN SURESI"
            )

            return

        time.sleep(
            CHECK_INTERVAL
        )


def main():

    RECORDINGS_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    print("=" * 72)
    print("SALESGPT STEREO AUTO-CHANNEL VAD")
    print("=" * 72)

    print(
        f"Recordings: "
        f"{RECORDINGS_DIR}"
    )

    existing = {
        p.name
        for p in RECORDINGS_DIR.glob(
            "customer_*.wav"
        )
    }

    print(
        f"Eski kayitlar ignore: "
        f"{len(existing)}"
    )

    print(
        "Yeni canli cagri bekleniyor..."
    )

    threads = {}

    while True:

        current = {
            p.name: p
            for p in RECORDINGS_DIR.glob(
                "customer_*.wav"
            )
        }

        for name, path in current.items():

            if name in existing:
                continue

            existing.add(
                name
            )

            t = threading.Thread(
                target=monitor_call,
                args=(path,),
                daemon=True,
            )

            threads[name] = t
            t.start()

        finished = [
            name
            for name, thread
            in threads.items()
            if not thread.is_alive()
        ]

        for name in finished:

            threads.pop(
                name,
                None,
            )

        time.sleep(0.05)


if __name__ == "__main__":
    main()