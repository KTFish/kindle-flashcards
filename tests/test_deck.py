"""Tests for reading Anki deck notes via AnkiConnect or SQLite."""

import json
from pathlib import Path
import sqlite3
from unittest.mock import MagicMock, patch
import urllib.error

import pytest
from deck import DeckUnavailable, _load_from_ankiconnect, existing_sentences


@pytest.fixture
def mock_sqlite_collection(tmp_path: Path) -> Path:
    """Create a minimal Anki SQLite collection fixture."""
    db_path = tmp_path / "collection.anki2"
    conn = sqlite3.connect(str(db_path))
    cur = conn.cursor()

    # Create tables matching Anki schema
    cur.execute(
        "CREATE TABLE decks (id INTEGER PRIMARY KEY, name TEXT NOT NULL);"
    )
    cur.execute(
        "CREATE TABLE cards (id INTEGER PRIMARY KEY, nid INTEGER NOT NULL, did INTEGER NOT NULL);"
    )
    cur.execute(
        "CREATE TABLE notes (id INTEGER PRIMARY KEY, flds TEXT NOT NULL);"
    )

    # Insert decks (including subdeck with \x1f)
    cur.execute("INSERT INTO decks VALUES (1, 'Default');")
    cur.execute("INSERT INTO decks VALUES (10, 'kindle-german');")
    cur.execute("INSERT INTO decks VALUES (11, 'kindle-german\x1fsubdeck');")

    # Insert notes: flds separated by \x1f
    # Note 1: Cloze note with HTML
    n1_flds = "<p>Er {{c1::ging::gehen}} nach <b>Hause</b>.</p>\x1fExtra Field 1\x1fExtra Field 2"
    # Note 2: Plain sentence with quotes
    n2_flds = "„Das ist die Wahrheit“, sagte er.\x1fDefinition"
    # Note 3: Belongs to Default deck
    n3_flds = "Should not be included.\x1fNone"

    cur.execute("INSERT INTO notes VALUES (101, ?);", (n1_flds,))
    cur.execute("INSERT INTO notes VALUES (102, ?);", (n2_flds,))
    cur.execute("INSERT INTO notes VALUES (103, ?);", (n3_flds,))

    # Insert cards
    cur.execute("INSERT INTO cards VALUES (1001, 101, 10);")
    cur.execute("INSERT INTO cards VALUES (1002, 102, 11);")  # card in subdeck
    cur.execute("INSERT INTO cards VALUES (1003, 103, 1);")   # card in Default deck

    conn.commit()
    conn.close()
    return db_path


class TestAnkiConnect:
    def test_ankiconnect_success(self):
        deck_name = "kindle-german"

        def mock_urlopen(req, timeout=3.0):
            data = json.loads(req.data.decode("utf-8"))
            action = data.get("action")
            mock_resp = MagicMock()

            if action == "deckNames":
                payload = {"result": ["Default", "kindle-german"], "error": None}
            elif action == "findNotes":
                payload = {"result": [101, 102], "error": None}
            elif action == "notesInfo":
                payload = {
                    "result": [
                        {
                            "noteId": 101,
                            "fields": {
                                "Text": {
                                    "value": "<div>Er {{c1::sah::sehen}} sie an.</div>",
                                    "order": 0,
                                },
                                "Back": {"value": "sehen", "order": 1},
                            },
                        },
                        {
                            "noteId": 102,
                            "fields": {
                                "Text": {
                                    "value": "„Ein zweiter Satz!“",
                                    "order": 0,
                                },
                            },
                        },
                    ],
                    "error": None,
                }
            else:
                payload = {"result": None, "error": f"Unknown action: {action}"}

            mock_resp.read.return_value = json.dumps(payload).encode("utf-8")
            mock_resp.__enter__.return_value = mock_resp
            return mock_resp

        with patch("urllib.request.urlopen", side_effect=mock_urlopen):
            sentences = existing_sentences(deck_name)

        assert sentences == {"er sah sie an", "ein zweiter satz"}

    def test_ankiconnect_deck_not_found(self):
        def mock_urlopen(req, timeout=3.0):
            mock_resp = MagicMock()
            payload = {"result": ["Default"], "error": None}
            mock_resp.read.return_value = json.dumps(payload).encode("utf-8")
            mock_resp.__enter__.return_value = mock_resp
            return mock_resp

        with patch("urllib.request.urlopen", side_effect=mock_urlopen):
            res = _load_from_ankiconnect("nonexistent-deck", "http://localhost:8765")
            assert res is None


class TestSqliteFallback:
    def test_sqlite_fixture_extraction(self, mock_sqlite_collection: Path):
        # Force AnkiConnect to fail so it falls back to SQLite
        with patch("urllib.request.urlopen", side_effect=urllib.error.URLError("Refused")):
            sentences = existing_sentences(
                "kindle-german", collection_path=mock_sqlite_collection
            )

        assert "er ging nach hause" in sentences
        assert "das ist die wahrheit sagte er" in sentences
        assert "should not be included" not in sentences

    def test_sqlite_legacy_col_decks_json(self, tmp_path: Path):
        """Test fallback when decks table does not exist but col table has decks JSON."""
        db_path = tmp_path / "legacy.anki2"
        conn = sqlite3.connect(str(db_path))
        cur = conn.cursor()

        cur.execute("CREATE TABLE col (decks TEXT);")
        cur.execute(
            "CREATE TABLE cards (id INTEGER PRIMARY KEY, nid INTEGER NOT NULL, did INTEGER NOT NULL);"
        )
        cur.execute("CREATE TABLE notes (id INTEGER PRIMARY KEY, flds TEXT NOT NULL);")

        decks_json = json.dumps({"42": {"id": 42, "name": "kindle-german"}})
        cur.execute("INSERT INTO col VALUES (?);", (decks_json,))
        cur.execute("INSERT INTO notes VALUES (1, 'Legacy Satz.\x1fBack');")
        cur.execute("INSERT INTO cards VALUES (10, 1, 42);")

        conn.commit()
        conn.close()

        with patch("urllib.request.urlopen", side_effect=urllib.error.URLError("Refused")):
            sentences = existing_sentences(
                "kindle-german", collection_path=db_path
            )

        assert sentences == {"legacy satz"}


class TestDeckUnavailable:
    def test_deck_unavailable_raises_clear_error(self, tmp_path: Path):
        nonexistent_db = tmp_path / "empty.anki2"
        with patch("urllib.request.urlopen", side_effect=urllib.error.URLError("Refused")):
            with pytest.raises(DeckUnavailable) as exc_info:
                existing_sentences("mystery-deck", collection_path=nonexistent_db)

            assert "mystery-deck" in str(exc_info.value)
            assert "unavailable" in str(exc_info.value).lower()
