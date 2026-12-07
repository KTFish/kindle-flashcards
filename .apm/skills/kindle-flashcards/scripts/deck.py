"""Read existing deck notes from Anki via AnkiConnect or SQLite fallback."""

import json
import os
from pathlib import Path
import shutil
import sqlite3
import tempfile
from typing import Optional, Union
import urllib.error
import urllib.request

from textnorm import normalize, strip_note


class DeckUnavailable(Exception):
    """Raised when neither AnkiConnect nor local collection.anki2 can provide deck notes."""
    pass


def discover_anki_collection_paths() -> list[Path]:
    """Auto-discover candidate collection.anki2 filepaths across standard OS locations."""
    candidates: list[Path] = []
    search_dirs: list[Path] = [
        Path.home() / "Library/Application Support/Anki2",
        Path.home() / ".local/share/Anki2",
        Path.home() / ".var/app/net.ankiweb.Anki/data/Anki2",
    ]

    appdata = os.environ.get("APPDATA")
    if appdata:
        search_dirs.append(Path(appdata) / "Anki2")

    for base in search_dirs:
        if base.is_dir():
            for p in base.glob("*/collection.anki2"):
                if p.is_file():
                    candidates.append(p)

    return candidates


def _ankiconnect_call(url: str, action: str, **params) -> dict:
    payload = json.dumps({"action": action, "version": 6, "params": params}).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=payload,
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=3.0) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _load_from_ankiconnect(deck: str, url: str) -> Optional[set[str]]:
    try:
        # Check available decks to verify deck existence
        names_res = _ankiconnect_call(url, "deckNames")
        all_decks = names_res.get("result", [])
        deck_prefix = f"{deck}::"
        matching_decks = [d for d in all_decks if d == deck or d.startswith(deck_prefix)]
        if not matching_decks:
            # Deck does not exist in AnkiConnect
            return None

        # Fetch note IDs
        find_res = _ankiconnect_call(url, "findNotes", query=f'deck:"{deck}"')
        note_ids = find_res.get("result", [])
        if not note_ids:
            return set()

        # Batch request notesInfo
        info_res = _ankiconnect_call(url, "notesInfo", notes=note_ids)
        notes = info_res.get("result", [])

        sentences: set[str] = set()
        for note in notes:
            fields = note.get("fields", {})
            if not fields:
                continue

            field_objs = list(fields.values())
            # Sort by field 'order' if available
            field_objs.sort(key=lambda f: f.get("order", 0) if isinstance(f, dict) else 0)

            first_val = (
                field_objs[0].get("value", "")
                if isinstance(field_objs[0], dict)
                else str(field_objs[0])
            )
            norm = normalize(strip_note(first_val))
            if norm:
                sentences.add(norm)

        return sentences

    except (urllib.error.URLError, TimeoutError, ConnectionError, OSError):
        return None


def _extract_from_sqlite_path(deck: str, db_path: Path) -> Optional[set[str]]:
    if not db_path.is_file():
        return None

    # Work on a temporary copy to avoid database locks
    with tempfile.NamedTemporaryFile(suffix=".anki2") as tmp:
        try:
            shutil.copy2(db_path, tmp.name)
        except OSError:
            return None

        conn = sqlite3.connect(tmp.name)
        try:
            cur = conn.cursor()

            # 1. Check for decks table
            cur.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='decks'")
            has_decks_table = cur.fetchone() is not None

            deck_map: dict[int, str] = {}
            if has_decks_table:
                cur.execute("SELECT id, name FROM decks")
                for did, name in cur.fetchall():
                    deck_map[did] = name.replace("\x1f", "::")
            else:
                # Check legacy schema col.decks JSON
                cur.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='col'")
                if cur.fetchone() is not None:
                    cur.execute("SELECT decks FROM col")
                    row = cur.fetchone()
                    if row and row[0]:
                        raw_json = json.loads(row[0])
                        for did_str, dinfo in raw_json.items():
                            deck_map[int(did_str)] = dinfo["name"].replace("\x1f", "::")

            matching_ids = [
                did
                for did, dname in deck_map.items()
                if dname == deck or dname.startswith(f"{deck}::")
            ]
            if not matching_ids:
                return None

            placeholders = ",".join("?" for _ in matching_ids)
            cur.execute(
                f"SELECT DISTINCT n.flds FROM cards c JOIN notes n ON c.nid = n.id WHERE c.did IN ({placeholders})",
                matching_ids,
            )

            sentences: set[str] = set()
            for (flds,) in cur.fetchall():
                first_field = flds.split("\x1f")[0]
                norm = normalize(strip_note(first_field))
                if norm:
                    sentences.add(norm)

            return sentences

        finally:
            conn.close()


def _load_from_sqlite(
    deck: str, collection_path: Optional[Union[str, Path]] = None
) -> Optional[set[str]]:
    if collection_path:
        paths = [Path(collection_path)]
    else:
        paths = discover_anki_collection_paths()

    for path in paths:
        res = _extract_from_sqlite_path(deck, path)
        if res is not None:
            return res

    return None


def existing_sentences(
    deck: str,
    ankiconnect_url: str = "http://localhost:8765",
    collection_path: Optional[Union[str, Path]] = None,
) -> set[str]:
    """Retrieve normalized first-field sentences for a given deck.

    Cascade:
    1. AnkiConnect at ankiconnect_url.
    2. Read-only copy of collection.anki2 (auto-discovered or provided).
    3. DeckUnavailable raised if neither succeeds.
    """
    # 1. Cascade step 1: AnkiConnect
    ac_result = _load_from_ankiconnect(deck, ankiconnect_url)
    if ac_result is not None:
        return ac_result

    # 2. Cascade step 2: SQLite read-only copy
    sql_result = _load_from_sqlite(deck, collection_path)
    if sql_result is not None:
        return sql_result

    # 3. Neither works
    raise DeckUnavailable(
        f"Deck '{deck}' is unavailable: could not connect to AnkiConnect at {ankiconnect_url} "
        f"and could not find or read matching deck in local collection.anki2."
    )
