from __future__ import annotations

import gzip
from pathlib import Path
from typing import TextIO


def open_text_auto(path: str | Path) -> TextIO:
    source = Path(path)
    if source.suffix == ".gz":
        return gzip.open(source, "rt", encoding="utf-8")
    return source.open("r", encoding="utf-8")
