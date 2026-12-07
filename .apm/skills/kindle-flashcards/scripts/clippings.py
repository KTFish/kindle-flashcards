"""Kindle My Clippings parser and overlap filter."""

from dataclasses import dataclass
from pathlib import Path
import re
from typing import Union

_HIGHLIGHT_KEYWORD_PATTERN = re.compile(r"\b(?:highlight|markierung)\b", re.IGNORECASE)
_LOCATION_PATTERN = re.compile(
    r"(?:location|position)\s+([0-9,]+)(?:\s*-\s*([0-9,]+))?",
    re.IGNORECASE,
)
_PAGE_PATTERN = re.compile(
    r"(?:page|seite)\s+([0-9,]+)(?:\s*-\s*([0-9,]+))?",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class Highlight:
    book: str
    start: int
    end: int
    text: str


def _parse_range(meta: str) -> tuple[int, int]:
    """Extract start and end position/page numbers from the metadata line."""
    m = _LOCATION_PATTERN.search(meta)
    if not m:
        m = _PAGE_PATTERN.search(meta)
    if m:
        start = int(m.group(1).replace(",", ""))
        end = int(m.group(2).replace(",", "")) if m.group(2) else start
        return start, end
    return 0, 0


def parse(path: Union[str, Path]) -> list[Highlight]:
    """Parse My Clippings.txt, skipping notes and bookmarks, handling German/English metadata and BOM."""
    path = Path(path)
    with path.open("r", encoding="utf-8-sig") as f:
        content = f.read()

    entries = content.split("==========")
    highlights: list[Highlight] = []

    for entry in entries:
        lines = [line.strip("\r") for line in entry.strip().split("\n")]
        if len(lines) < 2:
            continue

        book = lines[0].strip()
        meta = lines[1].strip()

        # Filter out notes, bookmarks, etc. Only keep highlights.
        if not _HIGHLIGHT_KEYWORD_PATTERN.search(meta):
            continue

        text = "\n".join(lines[2:]).strip()
        if not text:
            continue

        start, end = _parse_range(meta)
        highlights.append(Highlight(book=book, start=start, end=end, text=text))

    return highlights


def drop_overlaps(items: list[Highlight]) -> list[Highlight]:
    """Drop overlapping highlights per book:

    - Identical range keeps the last one.
    - Ranges contained in a wider range are dropped.
    """
    if not items:
        return []

    # Step 1: For identical (book, start, end), keep only the last occurrence.
    last_indices: dict[tuple[str, int, int], int] = {}
    for idx, h in enumerate(items):
        last_indices[(h.book, h.start, h.end)] = idx

    deduped: list[Highlight] = [
        h for idx, h in enumerate(items) if last_indices[(h.book, h.start, h.end)] == idx
    ]

    # Step 2: Drop any highlight contained within a strictly wider range for the same book.
    result: list[Highlight] = []
    for h in deduped:
        contained = False
        for other in deduped:
            if other is h or other.book != h.book:
                continue
            # Check if other strictly contains h
            if other.start <= h.start and h.end <= other.end:
                if (other.start < h.start) or (h.end < other.end):
                    contained = True
                    break
        if not contained:
            result.append(h)

    return result
