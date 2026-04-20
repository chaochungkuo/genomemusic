from __future__ import annotations

from pathlib import Path

from .models import Composition, FeatureTimeline, MusicEvent

PENTATONIC = [48, 50, 52, 55, 57, 60, 62, 64, 67, 69]
HARMONY_INTERVALS = [0, 7, 12]


def compose_from_timeline(timeline: FeatureTimeline) -> Composition:
    tempo_bpm = _tempo_from_timeline(timeline)
    events: list[MusicEvent] = []

    for index, window in enumerate(timeline.windows):
        melodic_driver = window.gc_fraction
        if timeline.format_name == "bam" and window.mapq_mean is not None:
            melodic_driver = min(1.0, 0.65 * melodic_driver + 0.35 * (window.mapq_mean / 60.0))
        pitch_index = min(int(melodic_driver * (len(PENTATONIC) - 1)), len(PENTATONIC) - 1)
        note = PENTATONIC[pitch_index]
        duration = 0.4 + (window.complexity * 1.2)
        quality_boost = 0 if window.quality_mean is None else min(18, int(window.quality_mean / 3))
        mapq_boost = 0 if window.mapq_mean is None else min(15, int(window.mapq_mean / 4))
        mismatch_drag = 0 if window.mismatch_rate is None else int(window.mismatch_rate * 80)
        velocity = max(
            35,
            min(
                118,
                int(48 + (window.at_fraction * 38) - (window.n_fraction * 28) + quality_boost + mapq_boost - mismatch_drag),
            ),
        )
        start_beat = _start_beat(index, timeline.format_name, window.records)

        events.append(
            MusicEvent(
                start_beat=round(start_beat, 3),
                duration_beats=round(duration, 3),
                note=note,
                velocity=velocity,
                track=window.sequence_name,
            )
        )

        # Add light harmony for more musical contrast when windows are richer.
        if window.complexity >= 0.75:
            harmony_note = min(84, note + HARMONY_INTERVALS[index % len(HARMONY_INTERVALS)])
            events.append(
                MusicEvent(
                    start_beat=round(start_beat + 0.125, 3),
                    duration_beats=round(max(0.35, duration - 0.15), 3),
                    note=harmony_note,
                    velocity=max(28, velocity - 14),
                    track=f"{window.sequence_name}:harmony",
                )
            )

    title = f"Genomusic: {Path(timeline.source_path).name}"
    return Composition(
        title=title,
        tempo_bpm=tempo_bpm,
        scale="C pentatonic",
        source_path=timeline.source_path,
        events=events,
    )


def _tempo_from_timeline(timeline: FeatureTimeline) -> int:
    if not timeline.windows:
        return 90
    avg_gc = sum(window.gc_fraction for window in timeline.windows) / len(timeline.windows)
    avg_complexity = sum(window.complexity for window in timeline.windows) / len(timeline.windows)
    avg_mapq = sum((window.mapq_mean or 0.0) for window in timeline.windows) / len(timeline.windows)
    return max(60, min(156, int(68 + avg_gc * 40 + avg_complexity * 24 + (avg_mapq / 60.0) * 12)))


def _start_beat(index: int, format_name: str, records: int) -> float:
    if format_name == "fastq":
        density = min(1.8, 0.7 + (records / 20_000))
        return index * density
    if format_name == "bam":
        density = min(1.5, 0.6 + (records / 2_000))
        return index * density
    return index * 0.75
