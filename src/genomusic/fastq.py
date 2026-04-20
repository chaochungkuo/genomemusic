from __future__ import annotations

from collections import Counter
from pathlib import Path

from .io_utils import open_text_auto
from .models import FeatureTimeline, SequenceWindowFeature


def extract_fastq_timeline(path: str | Path, reads_per_window: int = 10_000) -> FeatureTimeline:
    source = Path(path)
    timeline = FeatureTimeline(source_path=str(source), format_name="fastq", total_bases=0)

    counts: Counter[str] = Counter()
    batch_bases = 0
    batch_quality = 0.0
    batch_reads = 0
    window_index = 0
    batch_start = 0

    def flush_batch() -> None:
        nonlocal counts
        nonlocal batch_bases
        nonlocal batch_quality
        nonlocal batch_reads
        nonlocal window_index
        nonlocal batch_start

        if batch_reads == 0 or batch_bases == 0:
            return

        complexity = _normalized_complexity(counts)
        feature = SequenceWindowFeature(
            sequence_name=f"reads_{batch_start + 1}-{batch_start + batch_reads}",
            window_index=window_index,
            start=batch_start,
            end=batch_start + batch_reads,
            length=batch_bases,
            gc_fraction=(counts["G"] + counts["C"]) / batch_bases,
            at_fraction=(counts["A"] + counts["T"]) / batch_bases,
            n_fraction=counts["N"] / batch_bases,
            complexity=complexity,
            records=batch_reads,
            quality_mean=batch_quality / batch_bases,
        )
        timeline.windows.append(feature)
        timeline.total_bases += batch_bases
        batch_start += batch_reads
        window_index += 1
        counts = Counter()
        batch_bases = 0
        batch_quality = 0.0
        batch_reads = 0

    with open_text_auto(source) as handle:
        while True:
            header = handle.readline()
            if not header:
                break
            sequence = handle.readline()
            plus = handle.readline()
            quality = handle.readline()
            if not sequence or not plus or not quality:
                raise ValueError("Malformed FASTQ record: incomplete 4-line block.")

            bases = sequence.strip().upper()
            qual = quality.strip()
            if len(bases) != len(qual):
                raise ValueError("Malformed FASTQ record: sequence and quality lengths differ.")

            counts.update(base for base in bases if base in {"A", "C", "G", "T", "N"})
            batch_bases += len(bases)
            batch_quality += sum(max(0, ord(char) - 33) for char in qual)
            batch_reads += 1

            if batch_reads >= reads_per_window:
                flush_batch()

    flush_batch()
    return timeline


def _normalized_complexity(counts: Counter[str]) -> float:
    observed = sum(1 for base in ("A", "C", "G", "T") if counts[base] > 0)
    return observed / 4.0
