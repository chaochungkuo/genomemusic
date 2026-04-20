from __future__ import annotations

import math
import shutil
import struct
import subprocess
import wave
from pathlib import Path

from .models import Composition

SAMPLE_RATE = 22_050
AMPLITUDE = 0.22


def write_wav(composition: Composition, output_path: str | Path) -> Path:
    target = Path(output_path)
    total_seconds = _composition_duration_seconds(composition) + 0.5
    frame_count = max(1, int(total_seconds * SAMPLE_RATE))
    frames = [0.0] * frame_count

    for event in composition.events:
        start_second = _beat_to_seconds(event.start_beat, composition.tempo_bpm)
        duration_second = _beat_to_seconds(event.duration_beats, composition.tempo_bpm)
        frequency = _midi_to_frequency(event.note)
        start_index = max(0, int(start_second * SAMPLE_RATE))
        end_index = min(frame_count, int((start_second + duration_second) * SAMPLE_RATE))
        if end_index <= start_index:
            continue

        for index in range(start_index, end_index):
            elapsed = (index - start_index) / SAMPLE_RATE
            envelope = _envelope(elapsed, duration_second)
            sample = math.sin(2.0 * math.pi * frequency * elapsed)
            frames[index] += sample * envelope * AMPLITUDE * (event.velocity / 127.0)

    with wave.open(str(target), "wb") as handle:
        handle.setnchannels(1)
        handle.setsampwidth(2)
        handle.setframerate(SAMPLE_RATE)
        pcm = bytearray()
        for value in frames:
            clipped = max(-1.0, min(1.0, value))
            pcm.extend(struct.pack("<h", int(clipped * 32767)))
        handle.writeframes(pcm)

    return target


def play_audio(path: str | Path) -> bool:
    target = Path(path)
    for command in ("afplay", "aplay"):
        binary = shutil.which(command)
        if binary:
            subprocess.run([binary, str(target)], check=False)
            return True
    return False


def _beat_to_seconds(beats: float, tempo_bpm: int) -> float:
    return beats * (60.0 / tempo_bpm)


def _composition_duration_seconds(composition: Composition) -> float:
    if not composition.events:
        return 0.0
    return max(
        _beat_to_seconds(event.start_beat + event.duration_beats, composition.tempo_bpm)
        for event in composition.events
    )


def _midi_to_frequency(note: int) -> float:
    return 440.0 * (2.0 ** ((note - 69) / 12.0))


def _envelope(elapsed: float, duration: float) -> float:
    attack = min(0.03, duration * 0.2)
    release = min(0.15, duration * 0.4)
    if attack > 0 and elapsed < attack:
        return elapsed / attack
    if release > 0 and elapsed > max(0.0, duration - release):
        return max(0.0, (duration - elapsed) / release)
    return 1.0
