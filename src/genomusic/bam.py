from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path

import pysam

from .models import FeatureTimeline, SequenceWindowFeature


@dataclass(slots=True)
class _BinStats:
    read_count: int = 0
    aligned_bases: int = 0
    mapq_sum: int = 0
    mismatch_sum: int = 0
    indel_sum: int = 0


def extract_bam_timeline(path: str | Path, bin_size: int = 100_000) -> FeatureTimeline:
    source = Path(path)
    timeline = FeatureTimeline(source_path=str(source), format_name="bam", total_bases=0)
    bins: dict[tuple[str, int], _BinStats] = defaultdict(_BinStats)

    with pysam.AlignmentFile(str(source), "rb" if source.suffix == ".bam" else "r") as handle:
        for read in handle.fetch(until_eof=True):
            if read.is_unmapped or read.reference_start is None or read.reference_name is None:
                continue

            aligned_bases = read.query_alignment_length or 0
            if aligned_bases == 0:
                continue

            bin_index = read.reference_start // bin_size
            stats = bins[(read.reference_name, bin_index)]
            stats.read_count += 1
            stats.aligned_bases += aligned_bases
            stats.mapq_sum += int(read.mapping_quality)
            stats.mismatch_sum += _nm_tag(read)
            stats.indel_sum += _indel_bases(read)

    for window_index, ((reference_name, bin_index), stats) in enumerate(sorted(bins.items())):
        start = bin_index * bin_size
        end = start + bin_size
        coverage_density = min(1.0, stats.aligned_bases / max(1, bin_size))
        mapq_mean = stats.mapq_sum / stats.read_count if stats.read_count else 0.0
        mismatch_rate = stats.mismatch_sum / stats.aligned_bases if stats.aligned_bases else 0.0
        indel_rate = stats.indel_sum / stats.aligned_bases if stats.aligned_bases else 0.0
        complexity = min(1.0, 0.3 + coverage_density * 0.5 + (mapq_mean / 60.0) * 0.2)

        timeline.windows.append(
            SequenceWindowFeature(
                sequence_name=reference_name,
                window_index=window_index,
                start=start,
                end=end,
                length=stats.aligned_bases,
                gc_fraction=min(1.0, mapq_mean / 60.0),
                at_fraction=max(0.0, 1.0 - mismatch_rate),
                n_fraction=min(1.0, indel_rate),
                complexity=complexity,
                records=stats.read_count,
                mapq_mean=mapq_mean,
                mismatch_rate=mismatch_rate,
                indel_rate=indel_rate,
            )
        )
        timeline.total_bases += stats.aligned_bases

    return timeline


def _nm_tag(read: pysam.AlignedSegment) -> int:
    try:
        return int(read.get_tag("NM"))
    except KeyError:
        return 0


def _indel_bases(read: pysam.AlignedSegment) -> int:
    total = 0
    for op, length in read.cigartuples or []:
        if op in {1, 2}:
            total += int(length)
    return total
