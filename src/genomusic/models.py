from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(slots=True)
class SequenceWindowFeature:
    sequence_name: str
    window_index: int
    start: int
    end: int
    length: int
    gc_fraction: float
    at_fraction: float
    n_fraction: float
    complexity: float
    records: int = 1
    quality_mean: float | None = None
    mapq_mean: float | None = None
    mismatch_rate: float | None = None
    indel_rate: float | None = None


@dataclass(slots=True)
class FeatureTimeline:
    source_path: str
    format_name: str
    total_bases: int
    windows: list[SequenceWindowFeature] = field(default_factory=list)


@dataclass(slots=True)
class MusicEvent:
    start_beat: float
    duration_beats: float
    note: int
    velocity: int
    track: str


@dataclass(slots=True)
class Composition:
    title: str
    tempo_bpm: int
    scale: str
    source_path: str
    events: list[MusicEvent]
