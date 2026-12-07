"""Tests for clippings parsing and overlap filtering."""

from pathlib import Path
import pytest
from clippings import Highlight, drop_overlaps, parse


class TestParseClippings:
    def test_english_highlight(self, tmp_path: Path):
        content = (
            "The Great Gatsby (F. Scott Fitzgerald)\n"
            "- Your Highlight on page 15 | location 220-225 | Added on Friday, 12 June 2020 18:22:15\n"
            "\n"
            "In my younger and more vulnerable years...\n"
            "==========\n"
        )
        file_path = tmp_path / "clippings.txt"
        file_path.write_text(content, encoding="utf-8")

        result = parse(file_path)
        assert len(result) == 1
        assert result[0] == Highlight(
            book="The Great Gatsby (F. Scott Fitzgerald)",
            start=220,
            end=225,
            text="In my younger and more vulnerable years...",
        )

    def test_german_highlight(self, tmp_path: Path):
        content = (
            "Der Process (Franz Kafka)\n"
            "- Ihre Markierung auf Position 100-105 | Hinzugefügt am Montag, 1. Januar 2024 12:00:00\n"
            "\n"
            "Jemand mußte Josef K. verleumdet haben.\n"
            "==========\n"
        )
        file_path = tmp_path / "clippings.txt"
        file_path.write_text(content, encoding="utf-8")

        result = parse(file_path)
        assert len(result) == 1
        assert result[0] == Highlight(
            book="Der Process (Franz Kafka)",
            start=100,
            end=105,
            text="Jemand mußte Josef K. verleumdet haben.",
        )

    def test_single_location_or_page(self, tmp_path: Path):
        content = (
            "Book One\n"
            "- Your Highlight at location 450 | Added on ...\n"
            "\n"
            "Highlight one.\n"
            "==========\n"
            "Book Two\n"
            "- Ihre Markierung auf Seite 42 | Hinzugefügt am ...\n"
            "\n"
            "Highlight two.\n"
            "==========\n"
        )
        file_path = tmp_path / "clippings.txt"
        file_path.write_text(content, encoding="utf-8")

        result = parse(file_path)
        assert len(result) == 2
        assert result[0].start == 450 and result[0].end == 450
        assert result[1].start == 42 and result[1].end == 42

    def test_notes_and_bookmarks_skipped(self, tmp_path: Path):
        content = (
            "Book A\n"
            "- Your Highlight on Location 10-12 | Added on ...\n"
            "\n"
            "Actual highlight.\n"
            "==========\n"
            "Book A\n"
            "- Your Note on Location 11 | Added on ...\n"
            "\n"
            "My personal note.\n"
            "==========\n"
            "Book A\n"
            "- Your Bookmark on Location 15 | Added on ...\n"
            "\n"
            "\n"
            "==========\n"
            "Book A\n"
            "- Ihre Notiz auf Position 20 | Hinzugefügt am ...\n"
            "\n"
            "Eine deutsche Notiz.\n"
            "==========\n"
            "Book A\n"
            "- Ihr Lesezeichen auf Position 25 | Hinzugefügt am ...\n"
            "\n"
            "==========\n"
        )
        file_path = tmp_path / "clippings.txt"
        file_path.write_text(content, encoding="utf-8")

        result = parse(file_path)
        assert len(result) == 1
        assert result[0].text == "Actual highlight."

    def test_utf8_bom_handling(self, tmp_path: Path):
        content = (
            "Book With BOM\n"
            "- Your Highlight on Location 50-60 | Added on ...\n"
            "\n"
            "Text with BOM.\n"
            "==========\n"
        )
        file_path = tmp_path / "clippings.txt"
        file_path.write_bytes(content.encode("utf-8-sig"))

        result = parse(file_path)
        assert len(result) == 1
        assert result[0].book == "Book With BOM"
        assert not result[0].book.startswith("\ufeff")


class TestDropOverlaps:
    def test_identical_ranges_keeps_last(self):
        h1 = Highlight("Book A", 100, 200, "Initial draft")
        h2 = Highlight("Book A", 100, 200, "Revised text")
        result = drop_overlaps([h1, h2])
        assert result == [h2]

    def test_nested_range_dropped_when_inside_wider(self):
        h_wide = Highlight("Book A", 100, 200, "Long sentence containing a phrase.")
        h_short = Highlight("Book A", 120, 150, "containing a phrase")
        
        # When wider appears first
        assert drop_overlaps([h_wide, h_short]) == [h_wide]
        # When shorter appears first
        assert drop_overlaps([h_short, h_wide]) == [h_wide]

    def test_non_overlapping_kept(self):
        h1 = Highlight("Book A", 100, 150, "Sentence one.")
        h2 = Highlight("Book A", 160, 200, "Sentence two.")
        assert drop_overlaps([h1, h2]) == [h1, h2]

    def test_partially_overlapping_kept(self):
        # Shifts/partial overlaps where neither strictly contains the other
        h1 = Highlight("Book A", 100, 150, "Start of thought...")
        h2 = Highlight("Book A", 120, 180, "...end of thought.")
        assert drop_overlaps([h1, h2]) == [h1, h2]

    def test_different_books_do_not_overlap(self):
        h1 = Highlight("Book A", 100, 200, "Book A highlight")
        h2 = Highlight("Book B", 120, 150, "Book B highlight")
        assert drop_overlaps([h1, h2]) == [h1, h2]
