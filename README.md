# Genomusic

Genomusic is a small command-line tool that turns genomic inputs into deterministic musical structure. It reads genomic files, extracts simple format-specific features, and writes:

- a JSON event stream
- a MIDI file
- an optional WAV preview

The current repository is meant to be installed directly from GitHub or from a local clone. It is not set up around a PyPI release workflow.

## License

MIT. See [LICENSE](/Users/ckuo/github/genomemusic/LICENSE).

## Supported inputs

- `FASTA` / `FASTA.gz`
- `FASTQ` / `FASTQ.gz`
- `BAM`
- `SAM`

Each format uses a different extraction strategy:

- `FASTA`: sequence windows
- `FASTQ`: read batches
- `BAM` / `SAM`: genomic bins over alignments

## Install

From a local clone:

```bash
git clone <your-fork-or-repo-url>
cd genomemusic
python3 -m pip install .
```

Directly from GitHub:

```bash
python3 -m pip install "git+https://github.com/<owner>/genomemusic.git"
```

Python `3.12+` is required.

## Usage

After installation, use the `genomusic` command:

```bash
genomusic path/to/sample.fasta --wav
genomusic path/to/reads.fastq.gz --reads-per-window 20000
genomusic path/to/alignments.bam --bin-size 50000 --play
```

By default, outputs are written next to the input file using the `.genomemusic` stem:

- `input.ext.genomemusic.json`
- `input.ext.genomemusic.mid`
- `input.ext.genomemusic.wav`

Useful flags:

- `--window-size`: FASTA window size
- `--reads-per-window`: FASTQ batch size
- `--bin-size`: BAM/SAM bin size
- `--output`: output stem or target file path
- `--wav`: also synthesize a WAV preview
- `--play`: synthesize and play the WAV if a local player is available
- `--preview-events`: show the first N events in the terminal

## Examples

The repo keeps sample data under [`examples/input/`](/Users/ckuo/github/genomemusic/examples/input) and committed outputs under [`examples/output/`](/Users/ckuo/github/genomemusic/examples/output).

Run against the included inputs:

```bash
genomusic examples/input/sample.fasta --wav --output examples/output/sample.fasta.genomemusic
genomusic examples/input/sample.fastq --wav --output examples/output/sample.fastq.genomemusic
genomusic examples/input/sample.bam --wav --output examples/output/sample.bam.genomemusic
```

## Project layout

- `src/genomusic/cli.py`: CLI entrypoint
- `src/genomusic/fasta.py`: FASTA feature extraction
- `src/genomusic/fastq.py`: FASTQ feature extraction
- `src/genomusic/bam.py`: BAM/SAM feature extraction
- `src/genomusic/compose.py`: deterministic music mapping
- `src/genomusic/midi.py`: MIDI export
- `src/genomusic/audio.py`: WAV synthesis and playback helpers
- `src/genomusic/render.py`: JSON export and terminal summaries
- `src/genomusic/models.py`: shared data structures
