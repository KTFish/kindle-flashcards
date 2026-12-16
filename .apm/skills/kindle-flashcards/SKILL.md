---
name: kindle-flashcards
description: Extract Kindle highlights, diff against an Anki deck, and generate deduplicated flashcards.
---

# Kindle Flashcards

Extract highlights from Kindle `My Clippings.txt`, deduplicate against existing Anki deck notes, and generate new flashcards.

## Process

### 1. Create feature branch

Create a dedicated branch for the new flashcard additions:

```bash
git checkout -b feat/add-flashcards-<book-slug>
```

### 2. Diff highlights

Determine the target deck:
1. Check the repository's `README.md` or configuration for the target Anki deck name (e.g. `german-generated::german-kindle`).
2. **If no target deck is specified by the user or found in the repository configuration/README, you MUST ask the user for the target deck name before proceeding.**

Run the deduplication diff script:

```bash
python scripts/diff.py --deck "<deck-name>" --clippings "<path-to-clippings>" --book "<book-title>" --out "new-highlights.json"
```

Options:
- `--deck`: Target Anki deck name (e.g. `german-generated::german-kindle`). Required.
- `--clippings`: Path to `My Clippings.txt` (default: `resources/raw/My Clippings.txt`).
- `--book`: Book title (auto-detected if file has only one book).
- `--out`: Path for output JSON (default: `new-highlights.json`).

The script emits metrics to stdout (`in file: ... | this book: ... | already in deck: ... | new: ...`) and writes unseen highlights to `new-highlights.json`.

### 3. Format flashcards & update deck

For each highlight in `new-highlights.json`:
- Read `references/styling-rules.md` for card structure, cloze deletion syntax (`{{c1::word::hint}}`), extra field conventions, definition anti-leakage rules, audio preservation rules, and required file headers.
- **Definition Quality & Anti-Leakage Rules:**
  - Strictly prohibit the target cloze word, base lemma, inflected forms, prefix/suffix derivations, and compound stems from appearing in the German definition.
  - Keep definitions concise (1 short sentence, 6–14 words) using plain student-friendly German (A2/B1 CEFR).
  - Never use academic or dictionary-like phrasing (e.g. avoid *"Bezeichnung für..."*).
- Format each card with clean sentence context and concise definitions/grammar notes.
- Ensure `deck.txt` includes the `#deck:<target-deck-name>` header directive (e.g. `#deck:german-generated::german-kindle`) so that cards import directly into the intended deck in Anki.
- **Audio Preservation:**
  - Check for existing user-added audio (`[sound:<filename>.mp3]`) in `deck.txt`, AnkiConnect, or exported deck files (e.g. `<deck-name>.txt`). Audio media is stored on AnkiWeb and not in the repository.
  - NEVER overwrite, delete, or strip `[sound:...]` tags from existing cards.
  - If existing cards in `deck.txt` are missing audio tags present in Anki/export, merge the audio markup into `deck.txt` before appending new cards.
- Append generated cards to `deck.txt`. Existing card rows must remain unmodified.
- Remove the temporary `new-highlights.json` file once cards are appended.

### 4. Commit and open Pull Request

Commit the new cards and open a PR for human review:

1. Check if the deck repository contains a pull request template (e.g. `.github/pull_request_template.md` or `.github/PULL_REQUEST_TEMPLATE.md`).
2. If a template exists, read it and populate every field accurately using the values from this run (`Book`, `New flashcards` count, `Total flashcards` count in `deck.txt`, `Deck`, and `Used skills and versions` from `apm.yml` / `apm.lock.yaml`), removing placeholder `...` and HTML comments, and pass the filled template as `--body` to `gh pr create`.
3. Otherwise, use a concise summary in `--body`.

```bash
git add deck.txt
git commit -m "feat(cards): add new flashcards from <book-title>"
git push -u origin feat/add-flashcards-<book-slug>
gh pr create --title "feat(cards): add flashcards from <book-title>" --body "<filled PR template or summary>"
```

### 5. Automated Release (After PR Merge)

Once the PR is manually reviewed and merged to `main`, the deck repository's GitHub Actions workflow (`.github/workflows/release.yml`, see `assets/deck-release.yml`) automatically:
- Triggers on push to `main` modifying `deck.txt`.
- Increments the semantic version tag (starting from `v0.1.0`).
- Publishes a GitHub Release with `deck.txt` attached as a downloadable asset.

## Bundled Scripts

- `scripts/diff.py` — diffs clippings against AnkiConnect or local `collection.anki2` (run with `--help`).
- `scripts/clippings.py` — parses clippings and filters overlaps.
- `scripts/deck.py` — queries AnkiConnect or SQLite database.
- `scripts/textnorm.py` — normalizes text and strips HTML/cloze markup.
