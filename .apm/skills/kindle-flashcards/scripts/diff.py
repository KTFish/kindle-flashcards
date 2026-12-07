"""CLI entry point: diff Kindle highlights against existing Anki deck cards."""

import argparse
from dataclasses import asdict
import json
from pathlib import Path
import sys
from typing import Optional

from clippings import Highlight, drop_overlaps, parse
from deck import DeckUnavailable, existing_sentences
from textnorm import normalize


def is_duplicate(norm_h: str, existing_deck_sentences: set[str]) -> bool:
    """Determine if a normalized highlight is already present in the deck.

    Matching rule:
    - Exact match: norm_h in existing_deck_sentences.
    - Containment: norm_h in s or s in norm_h.
    - Guard: skip containment checks for strings shorter than 15 characters.
    """
    if not norm_h:
        return True

    if norm_h in existing_deck_sentences:
        return True

    len_h = len(norm_h)
    for s in existing_deck_sentences:
        if len_h >= 15 and norm_h in s:
            return True
        if len(s) >= 15 and s in norm_h:
            return True

    return False


def filter_new_highlights(
    highlights: list[Highlight], existing_deck_sentences: set[str]
) -> tuple[list[Highlight], int]:
    """Filter highlights against existing deck sentences.

    Returns:
        (new_highlights, already_in_deck_count)
    """
    new_highlights: list[Highlight] = []
    already_in_deck = 0

    for h in highlights:
        norm_h = normalize(h.text)
        if is_duplicate(norm_h, existing_deck_sentences):
            already_in_deck += 1
        else:
            new_highlights.append(h)

    return new_highlights, already_in_deck


def run_diff(
    deck: Optional[str] = None,
    clippings_path: str = "resources/raw/My Clippings.txt",
    book: Optional[str] = None,
    out_path: str = "new-highlights.json",
    collection_path: Optional[str] = None,
) -> int:
    if not deck:
        print("Error: Target Anki deck name is required. Specify with --deck <deck-name>.", file=sys.stderr)
        return 1

    clippings_file = Path(clippings_path)
    if not clippings_file.is_file():
        print(f"Error: Clippings file not found: {clippings_path}", file=sys.stderr)
        return 1

    all_highlights = parse(clippings_file)
    in_file_count = len(all_highlights)

    # Overlap filter
    deduped_highlights = drop_overlaps(all_highlights)

    # Determine available books
    available_books = sorted(list(dict.fromkeys(h.book for h in deduped_highlights)))

    if book:
        # Match book by exact match or case-insensitive substring
        if book in available_books:
            selected_book = book
        else:
            matches = [b for b in available_books if book.lower() in b.lower()]
            if len(matches) == 1:
                selected_book = matches[0]
            elif len(matches) > 1:
                print(
                    f"Error: Ambiguous book '{book}'. Matches:\n"
                    + "\n".join(f"  - {b}" for b in matches),
                    file=sys.stderr,
                )
                return 1
            else:
                print(
                    f"Error: Book '{book}' not found in clippings. Available books:\n"
                    + "\n".join(f"  - {b}" for b in available_books),
                    file=sys.stderr,
                )
                return 1
    else:
        if len(available_books) == 0:
            selected_book = None
        elif len(available_books) == 1:
            selected_book = available_books[0]
        else:
            print(
                "Error: Multiple books found in clippings. Please specify --book with one of:\n"
                + "\n".join(f"  - {b}" for b in available_books),
                file=sys.stderr,
            )
            return 1

    if selected_book:
        this_book_highlights = [h for h in deduped_highlights if h.book == selected_book]
    else:
        this_book_highlights = []

    this_book_count = len(this_book_highlights)

    # Retrieve existing sentences from Anki
    try:
        existing = existing_sentences(deck, collection_path=collection_path)
    except DeckUnavailable as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1

    new_highlights, already_in_deck_count = filter_new_highlights(
        this_book_highlights, existing
    )
    new_count = len(new_highlights)

    # Write output JSON
    out_file = Path(out_path)
    out_file.parent.mkdir(parents=True, exist_ok=True)
    with out_file.open("w", encoding="utf-8") as f:
        json.dump([asdict(h) for h in new_highlights], f, indent=2, ensure_ascii=False)

    print(
        f"in file: {in_file_count} | this book: {this_book_count} | already in deck: {already_in_deck_count} | new: {new_count}"
    )
    return 0


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Diff Kindle highlights against existing Anki deck notes."
    )
    parser.add_argument(
        "--deck",
        default=None,
        help="Target Anki deck name (e.g. german-generated::german-kindle)",
    )
    parser.add_argument(
        "--clippings",
        default="resources/raw/My Clippings.txt",
        help="Path to My Clippings.txt (default: resources/raw/My Clippings.txt)",
    )
    parser.add_argument(
        "--book",
        default=None,
        help="Book title to filter by",
    )
    parser.add_argument(
        "--out",
        default="new-highlights.json",
        help="Path to output JSON file (default: new-highlights.json)",
    )

    args = parser.parse_args()
    exit_code = run_diff(
        deck=args.deck,
        clippings_path=args.clippings,
        book=args.book,
        out_path=args.out,
    )
    sys.exit(exit_code)


if __name__ == "__main__":
    main()
