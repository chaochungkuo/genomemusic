from __future__ import annotations

import json
from dataclasses import asdict
from pathlib import Path

from .models import Composition, FeatureTimeline


def write_composition_json(composition: Composition, output_path: str | Path) -> Path:
    target = Path(output_path)
    payload = {
        "title": composition.title,
        "tempo_bpm": composition.tempo_bpm,
        "scale": composition.scale,
        "source_path": composition.source_path,
        "events": [asdict(event) for event in composition.events],
    }
    target.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return target


def summarize_timeline(timeline: FeatureTimeline) -> str:
    if not timeline.windows:
        return "No musical windows were extracted."

    avg_gc = sum(window.gc_fraction for window in timeline.windows) / len(timeline.windows)
    avg_complexity = sum(window.complexity for window in timeline.windows) / len(timeline.windows)
    sequence_count = len({window.sequence_name for window in timeline.windows})
    parts = [
        f"format={timeline.format_name} sequences={sequence_count} "
        f"windows={len(timeline.windows)} bases={timeline.total_bases} "
        f"avg_gc={avg_gc:.3f} avg_complexity={avg_complexity:.3f}"
    ]
    quality_values = [window.quality_mean for window in timeline.windows if window.quality_mean is not None]
    mapq_values = [window.mapq_mean for window in timeline.windows if window.mapq_mean is not None]
    mismatch_values = [window.mismatch_rate for window in timeline.windows if window.mismatch_rate is not None]
    if quality_values:
        avg_quality = sum(quality_values) / len(quality_values)
        total_records = sum(window.records for window in timeline.windows)
        parts.append(f"records={total_records} avg_q={avg_quality:.2f}")
    elif any(window.records != 1 for window in timeline.windows):
        total_records = sum(window.records for window in timeline.windows)
        parts.append(f"records={total_records}")
    if mapq_values:
        parts.append(f"avg_mapq={sum(mapq_values) / len(mapq_values):.2f}")
    if mismatch_values:
        parts.append(f"avg_mismatch={sum(mismatch_values) / len(mismatch_values):.4f}")
    return " ".join(parts)


def preview_events(composition: Composition, limit: int = 8) -> str:
    if not composition.events:
        return "No events."
    lines = []
    for event in composition.events[:limit]:
        lines.append(
            f"beat={event.start_beat:>5.2f} dur={event.duration_beats:>4.2f} "
            f"note={event.note:>2} vel={event.velocity:>3} track={event.track}"
        )
    return "\n".join(lines)
