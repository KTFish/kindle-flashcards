"""Tests for diff.py meeting all acceptance criteria."""

import json
from pathlib import Path
import sqlite3
from unittest.mock import patch
import urllib.error

import pytest
from clippings import Highlight
from diff import filter_new_highlights, is_duplicate, run_diff


@pytest.fixture
def sample_clippings(tmp_path: Path) -> Path:
    clippings_file = tmp_path / "My Clippings.txt"
    content = (
        "Book A\n"
        "- Your Highlight on Location 10-20 | Added on ...\n"
        "\n"
        "Dies ist ein bekannter Satz aus dem Buch.\n"
        "==========\n"
        "Book A\n"
        "- Your Highlight on Location 30-40 | Added on ...\n"
        "\n"
        "Dies ist ein völlig neuer Satz hier.\n"
        "==========\n"
        "Book B\n"
        "- Your Highlight on Location 5-10 | Added on ...\n"
        "\n"
        "Ein Satz aus Buch B.\n"
        "==========\n"
    )
    clippings_file.write_text(content, encoding="utf-8")
    return clippings_file


@pytest.fixture
def anki_db_fixture(tmp_path: Path) -> Path:
    db_path = tmp_path / "collection.anki2"
    conn = sqlite3.connect(str(db_path))
    cur = conn.cursor()
    cur.execute("CREATE TABLE decks (id INTEGER PRIMARY KEY, name TEXT);")
    cur.execute("CREATE TABLE cards (id INTEGER PRIMARY KEY, nid INTEGER, did INTEGER);")
    cur.execute("CREATE TABLE notes (id INTEGER PRIMARY KEY, flds TEXT);")

    cur.execute("INSERT INTO decks VALUES (1, 'kindle-german');")
    # Existing card with "Dies ist ein bekannter Satz aus dem Buch."
    cur.execute(
        "INSERT INTO notes VALUES (10, 'Dies ist ein {{c1::bekannter}} Satz aus dem Buch.\x1fExtra');"
    )
    cur.execute("INSERT INTO cards VALUES (100, 10, 1);")

    conn.commit()
    conn.close()
    return db_path


class TestMatchingRules:
    def test_shifted_or_extended_range_is_duplicate(self):
        # Card contains: "dies ist ein bekannter satz aus dem buch"
        existing = {"dies ist ein bekannter satz aus dem buch"}

        # Extended highlight: includes additional words around the sentence
        extended = "hier beginnt es und dies ist ein bekannter satz aus dem buch und hier endet es"
        assert is_duplicate(extended, existing) is True

        # Narrower highlight (contained within card)
        narrower = "bekannter satz aus dem buch"
        assert is_duplicate(narrower, existing) is True

    def test_near_miss_shares_few_words_is_kept_new(self):
        # Card contains: "dies ist ein bekannter satz aus dem buch"
        existing = {"dies ist ein bekannter satz aus dem buch"}

        # Near-miss: shares "dies ist ein" and "buch", but is a different sentence
        near_miss = "dies ist ein unbekannter autor eines anderen buchs"
        assert is_duplicate(near_miss, existing) is False

    def test_short_fragment_guard(self):
        # Guard: skip containment check if length < 15
        existing = {"dies ist ein langer und interessanter satz"}
        short_fragment = "langer"  # 6 chars, substring of card

        # Because len < 15, containment check is skipped; not a duplicate
        assert is_duplicate(short_fragment, existing) is False

        # But exact match even if short IS a duplicate
        exact_short = "kurz"
        assert is_duplicate(exact_short, {"kurz"}) is True


class TestDiffCliAcceptance:
    def test_second_run_prints_new_zero(
        self, tmp_path: Path, anki_db_fixture: Path, capsys
    ):
        clippings_file = tmp_path / "clippings.txt"
        clippings_file.write_text(
            "Book A\n"
            "- Your Highlight on Location 10-20 | Added on ...\n"
            "\n"
            "Dies ist ein bekannter Satz aus dem Buch.\n"
            "==========\n",
            encoding="utf-8",
        )
        out_file = tmp_path / "new.json"

        # Force AnkiConnect to fail to use sqlite fixture
        with patch("urllib.request.urlopen", side_effect=urllib.error.URLError("Refused")):
            code = run_diff(
                deck="kindle-german",
                clippings_path=str(clippings_file),
                book="Book A",
                out_path=str(out_file),
                collection_path=str(anki_db_fixture),
            )

        assert code == 0
        captured = capsys.readouterr().out
        assert "in file: 1 | this book: 1 | already in deck: 1 | new: 0" in captured

        # Output JSON should be empty list
        with out_file.open("r", encoding="utf-8") as f:
            data = json.load(f)
        assert data == []

    def test_diff_identifies_new_highlight_and_writes_out(
        self, tmp_path: Path, anki_db_fixture: Path, sample_clippings: Path, capsys
    ):
        out_file = tmp_path / "new.json"

        with patch("urllib.request.urlopen", side_effect=urllib.error.URLError("Refused")):
            code = run_diff(
                deck="kindle-german",
                clippings_path=str(sample_clippings),
                book="Book A",
                out_path=str(out_file),
                collection_path=str(anki_db_fixture),
            )

        assert code == 0
        captured = capsys.readouterr().out
        assert "in file: 3 | this book: 2 | already in deck: 1 | new: 1" in captured

        with out_file.open("r", encoding="utf-8") as f:
            data = json.load(f)

        assert len(data) == 1
        assert data[0]["text"] == "Dies ist ein völlig neuer Satz hier."
        assert data[0]["book"] == "Book A"

    def test_multiple_books_without_book_flag_fails_with_list(
        self, tmp_path: Path, anki_db_fixture: Path, sample_clippings: Path, capsys
    ):
        out_file = tmp_path / "new.json"

        with patch("urllib.request.urlopen", side_effect=urllib.error.URLError("Refused")):
            code = run_diff(
                deck="kindle-german",
                clippings_path=str(sample_clippings),
                book=None,
                out_path=str(out_file),
                collection_path=str(anki_db_fixture),
            )

        assert code != 0
        err = capsys.readouterr().err
        assert "Multiple books found" in err
        assert "Book A" in err
        assert "Book B" in err

    def test_single_book_without_book_flag_auto_selects(
        self, tmp_path: Path, anki_db_fixture: Path, capsys
    ):
        single_book_clippings = tmp_path / "single_book.txt"
        single_book_clippings.write_text(
            "Only Book\n"
            "- Your Highlight on Location 1-2 | Added on ...\n"
            "\n"
            "Dies ist ein bekannter Satz aus dem Buch.\n"
            "==========\n",
            encoding="utf-8",
        )
        out_file = tmp_path / "new.json"

        with patch("urllib.request.urlopen", side_effect=urllib.error.URLError("Refused")):
            code = run_diff(
                deck="kindle-german",
                clippings_path=str(single_book_clippings),
                book=None,
                out_path=str(out_file),
                collection_path=str(anki_db_fixture),
            )

        assert code == 0
        captured = capsys.readouterr().out
        assert "this book: 1" in captured

    def test_no_anki_reachable_raises_clear_error_and_exits_non_zero(
        self, tmp_path: Path, sample_clippings: Path, capsys
    ):
        nonexistent_db = tmp_path / "nonexistent.anki2"
        out_file = tmp_path / "new.json"

        with patch("urllib.request.urlopen", side_effect=urllib.error.URLError("Refused")):
            code = run_diff(
                deck="missing-deck",
                clippings_path=str(sample_clippings),
                book="Book A",
                out_path=str(out_file),
                collection_path=str(nonexistent_db),
            )

        assert code != 0
        err = capsys.readouterr().err
        assert "unavailable" in err.lower()

    def test_missing_deck_argument_fails(
        self, tmp_path: Path, sample_clippings: Path, capsys
    ):
        code = run_diff(
            deck=None,
            clippings_path=str(sample_clippings),
            book="Book A",
            out_path=str(tmp_path / "new.json"),
        )
        assert code != 0
        err = capsys.readouterr().err
        assert "target anki deck name is required" in err.lower()
