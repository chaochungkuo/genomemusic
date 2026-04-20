from __future__ import annotations

import argparse
from pathlib import Path
import sys

from .audio import play_audio, write_wav
from .bam import extract_bam_timeline
from .compose import compose_from_timeline
from .fasta import extract_fasta_timeline
from .fastq import extract_fastq_timeline
from .midi import write_midi
from .render import preview_events, summarize_timeline, write_composition_json


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="genomusic",
        description="Turn genomic files into deterministic music-friendly event streams.",
    )
    parser.add_argument("input", help="Path to a genomic file.")
    parser.add_argument(
        "--window-size",
        type=int,
        default=10_000,
        help="Window size used for FASTA analysis.",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=None,
        help="Output stem or target file path. Default is derived from the input file.",
    )
    parser.add_argument(
        "--reads-per-window",
        type=int,
        default=10_000,
        help="Batch size used for FASTQ analysis.",
    )
    parser.add_argument(
        "--bin-size",
        type=int,
        default=100_000,
        help="Genomic bin size used for BAM analysis.",
    )
    parser.add_argument(
        "--wav",
        action="store_true",
        help="Also synthesize a WAV preview.",
    )
    parser.add_argument(
        "--play",
        action="store_true",
        help="Play the generated WAV if a local audio command is available.",
    )
    parser.add_argument(
        "--preview-events",
        type=int,
        default=8,
        help="Number of initial events to preview in the terminal.",
    )
    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()

    input_path = Path(args.input)
    if not input_path.exists():
        parser.error(f"input file not found: {input_path}")

    detected = _detect_format(input_path)
    if detected == "fasta":
        timeline = extract_fasta_timeline(input_path, window_size=args.window_size)
    elif detected == "fastq":
        timeline = extract_fastq_timeline(input_path, reads_per_window=args.reads_per_window)
    elif detected == "bam":
        timeline = extract_bam_timeline(input_path, bin_size=args.bin_size)
    else:
        parser.error(f"unsupported format for now: {detected}")
    composition = compose_from_timeline(timeline)
    json_path, midi_path, wav_path = _build_output_paths(input_path, args.output)
    write_composition_json(composition, json_path)
    write_midi(composition, midi_path)

    print(f"Genomusic analyzed: {input_path}")
    print(summarize_timeline(timeline))
    print(
        f"composition tempo={composition.tempo_bpm} scale={composition.scale} "
        f"events={len(composition.events)}"
    )
    print("event preview:")
    print(preview_events(composition, limit=max(1, args.preview_events)))
    print(f"wrote event stream: {json_path}")
    print(f"wrote midi: {midi_path}")

    generated_wav = False
    if args.wav or args.play:
        write_wav(composition, wav_path)
        generated_wav = True
        print(f"wrote wav: {wav_path}")

    if args.play:
        if not generated_wav:
            write_wav(composition, wav_path)
        played = play_audio(wav_path)
        if played:
            print("played wav preview")
        else:
            print("playback skipped: no supported local audio player found")
    return 0


def _detect_format(path: Path) -> str:
    suffixes = "".join(path.suffixes).lower()
    if suffixes.endswith((".fa", ".fasta", ".fna", ".fa.gz", ".fasta.gz", ".fna.gz")):
        return "fasta"
    if suffixes.endswith((".fq", ".fastq", ".fq.gz", ".fastq.gz")):
        return "fastq"
    if suffixes.endswith((".bam", ".sam")):
        return "bam"
    return "unknown"


def _build_output_paths(path: Path, output: Path | None) -> tuple[Path, Path, Path]:
    if output is not None:
        if output.suffix in {".json", ".mid", ".wav"}:
            base = output.with_suffix("")
        else:
            base = output
        return (
            Path(str(base) + ".json"),
            Path(str(base) + ".mid"),
            Path(str(base) + ".wav"),
        )

    filename = path.name[:-3] if path.name.endswith(".gz") else path.name
    base = path.with_name(f"{filename}.genomusic")
    return (
        Path(str(base) + ".json"),
        Path(str(base) + ".mid"),
        Path(str(base) + ".wav"),
    )


if __name__ == "__main__":
    sys.exit(main())
