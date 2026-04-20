from __future__ import annotations

import struct
from pathlib import Path

from .models import Composition

TICKS_PER_BEAT = 480


def write_midi(composition: Composition, output_path: str | Path) -> Path:
    target = Path(output_path)
    track_chunks = []

    tempo_microseconds = int(60_000_000 / composition.tempo_bpm)
    track_chunks.append((0, b"\xFF\x51\x03" + tempo_microseconds.to_bytes(3, "big")))
    track_chunks.append((0, b"\xFF\x03" + _varlen(len(composition.title.encode("utf-8"))) + composition.title.encode("utf-8")))

    for event in composition.events:
        start_tick = int(event.start_beat * TICKS_PER_BEAT)
        end_tick = int((event.start_beat + event.duration_beats) * TICKS_PER_BEAT)
        velocity = max(1, min(127, event.velocity))
        track_chunks.append((start_tick, bytes([0x90, event.note, velocity])))
        track_chunks.append((end_tick, bytes([0x80, event.note, 0])))

    track_chunks.sort(key=lambda item: (item[0], item[1][0] != 0x80))

    encoded = bytearray()
    last_tick = 0
    for tick, payload in track_chunks:
        delta = tick - last_tick
        encoded.extend(_varlen(delta))
        encoded.extend(payload)
        last_tick = tick
    encoded.extend(_varlen(0))
    encoded.extend(b"\xFF\x2F\x00")

    header = b"MThd" + struct.pack(">IHHH", 6, 0, 1, TICKS_PER_BEAT)
    track = b"MTrk" + struct.pack(">I", len(encoded)) + encoded
    target.write_bytes(header + track)
    return target


def _varlen(value: int) -> bytes:
    buffer = value & 0x7F
    out = bytearray()
    while True:
        value >>= 7
        if value:
            buffer <<= 8
            buffer |= (value & 0x7F) | 0x80
        else:
            break
    while True:
        out.append(buffer & 0xFF)
        if buffer & 0x80:
            buffer >>= 8
        else:
            break
    return bytes(out)
