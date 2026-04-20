from __future__ import annotations

from collections import Counter
from pathlib import Path

from .io_utils import open_text_auto
from .models import FeatureTimeline, SequenceWindowFeature


def extract_fasta_timeline(path: str | Path, window_size: int = 10_000) -> FeatureTimeline:
    source = Path(path)
    timeline = FeatureTimeline(source_path=str(source), format_name="fasta", total_bases=0)

    current_name: str | None = None
    buffer: list[str] = []
    window_index = 0
    sequence_start = 0

    def flush_buffer(*, final: bool = False) -> None:
        nonlocal buffer
        nonlocal window_index
        nonlocal sequence_start
        if not current_name or not buffer:
            buffer = []
            return

        while True:
            current_length = sum(len(part) for part in buffer)
            if current_length < window_size and not final:
                break
            if current_length == 0:
                break
            target_length = current_length if final and current_length < window_size else window_size
            chunk, remainder = _take_prefix(buffer, target_length)
            feature = _window_feature(
                sequence_name=current_name,
                window_index=window_index,
                start=sequence_start,
                chunk=chunk,
            )
            timeline.windows.append(feature)
            window_index += 1
            sequence_start += len(chunk)
            timeline.total_bases += len(chunk)
            buffer = remainder
            if not final:
                break

    with open_text_auto(source) as handle:
        for raw_line in handle:
            line = raw_line.strip()
            if not line:
                continue
            if line.startswith(">"):
                flush_buffer(final=True)
                current_name = line[1:].strip() or f"sequence_{window_index}"
                sequence_start = timeline.total_bases
                continue
            buffer.append(line.upper())
            flush_buffer()
        flush_buffer(final=True)

    return timeline


def _window_feature(
    *,
    sequence_name: str,
    window_index: int,
    start: int,
    chunk: str,
) -> SequenceWindowFeature:
    counts = Counter(base for base in chunk if base in {"A", "C", "G", "T", "N"})
    length = len(chunk)
    gc_fraction = (counts["G"] + counts["C"]) / length if length else 0.0
    at_fraction = (counts["A"] + counts["T"]) / length if length else 0.0
    n_fraction = counts["N"] / length if length else 0.0
    complexity = _normalized_complexity(counts, length)

    return SequenceWindowFeature(
        sequence_name=sequence_name,
        window_index=window_index,
        start=start,
        end=start + length,
        length=length,
        gc_fraction=gc_fraction,
        at_fraction=at_fraction,
        n_fraction=n_fraction,
        complexity=complexity,
    )


def _normalized_complexity(counts: Counter[str], length: int) -> float:
    if length == 0:
        return 0.0
    observed = sum(1 for base in ("A", "C", "G", "T") if counts[base] > 0)
    return observed / 4.0


def _take_prefix(parts: list[str], target_length: int) -> tuple[str, list[str]]:
    collected: list[str] = []
    remaining: list[str] = []
    consumed = 0

    for index, part in enumerate(parts):
        if consumed >= target_length:
            remaining.extend(parts[index:])
            break

        take = min(len(part), target_length - consumed)
        collected.append(part[:take])
        consumed += take

        if take < len(part):
            remaining.append(part[take:])
            remaining.extend(parts[index + 1 :])
            break
    return "".join(collected), remaining
