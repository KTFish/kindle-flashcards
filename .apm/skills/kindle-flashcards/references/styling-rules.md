# Flashcard Styling Rules

Card model: **Cloze** (`#separator:tab`, `#html:true`, `#guid column:1`, `#notetype:Cloze`, `#deck:<target-deck-name>`, `#tags column:4`).

## File Header

Every `deck.txt` file must include the `#deck:<target-deck-name>` header directive so that Anki imports cards directly into the intended deck:

```text
#separator:tab
#html:true
#guid column:1
#notetype:Cloze
#deck:<target-deck-name>
#tags column:4
```

> [!IMPORTANT]
> The `#deck:<target-deck-name>` directive (e.g. `#deck:german-generated::german-kindle`) ensures cards are routed into the proper deck in Anki even if another deck is currently active in the user's interface.

## Column Layout (.txt, Tab-Separated)

| Col | Field | Format / Template |
|---|---|---|
| **1** | **GUID** | Unique 16-hex character ID |
| **2** | **Text (Front)** | `<div style="font-size:1.2em;color:#2e9d5c;margin-bottom:0.8em">[German definition]</div><div>[Sentence with {{c1::target_word}}]</div>` (may optionally include `<div><br></div><div>[sound:<filename>.mp3]</div>`) |
| **3** | **Extra (Back)** | `<b>[lemma]</b><br><span style="opacity:0.85">EN: [English translations]<br>PL: [Polish translations]</span>` (may optionally include `<br>[sound:<filename>.mp3]`) |
| **4** | **Tags** | `kindle::[book-slug]` |

## Definition Quality & Anti-Leakage Guardrails

### 1. Strict Answer Concealment (Anti-Leakage)
In Anki cloze deletion, the definition is displayed directly above the context sentence on the front of the card. The definition must **NEVER** reveal or hint at the missing cloze word:
- **No target word:** Never include the exact cloze target word.
- **No base lemma:** Never include the uninflected dictionary lemma.
- **No inflected forms:** Never include conjugated verbs, plural forms, or declined adjectives.
- **No compound stems:** Never include compound words (*Komposita*) containing the stem (e.g. if the target is `fertigen`, do NOT use `anfertigen`, `Fertigung`, or `Fertigteil`).
- **No derivational roots:** If the target is `verhandeln`, do NOT use `Handlung` or `Verhandlung`.

### 2. Conciseness & Student-Friendly Register
- **Length:** Exactly 1 short sentence, between 6 and 14 words.
- **Language Level:** Plain, accessible German (A2/B1 CEFR vocabulary).
- **No Academic Meta-Language:** Never use dictionary-style phrasing such as *"Bezeichnung für..."*, *"Ein Substantiv, das..."*, or abstract nominalized constructions.
- **Direct Explanation:** Use simple verbs (*machen, bewirken, empfinden, scheinen, vertrauen, sprechen*) to explain the meaning clearly and simply.

### 3. Approved Archetypes & Anti-Patterns

| Target Word | ❌ Bad / Leaked Definition (Do NOT use) | ✅ Accepted Concise Definition |
|---|---|---|
| **verhandeln** | *Eine Verhandlung führen, um etwas auszuhandeln.* (Leaked lemma & stem) | *Offiziell über ein Problem sprechen, um eine Einigung zu finden.* |
| **der Aufwand** | *Menge an Energie, die man für etwas aufwendet.* (Leaked root) | *Die Mühe oder Zeit, die man für ein Ziel braucht.* |
| **zuverlässig** | *Wenn man sich auf jemanden verlassen kann.* (Leaked root) | *So, dass man einer Person oder Sache immer vertrauen kann.* |
| **anbieten** | *Ein Angebot machen.* (Leaked compound stem) | *Fragen, ob jemand etwas haben oder bekommen möchte.* |

## Audio Preservation Rules

- Users may add audio recordings or TTS directly in Anki / AnkiWeb (encoded as `[sound:<filename>.mp3]`).
- Audio media files are stored in AnkiWeb / local Anki media collections and are **not** committed to the git repository.
- The `[sound:...]` markup in `deck.txt` must always be preserved.
- **NEVER** strip, remove, or overwrite existing `[sound:...]` tags when editing cards or updating `deck.txt`.
- When syncing existing cards from AnkiConnect or exported text files, merge all audio tags into `deck.txt` so future imports do not wipe out audio in Anki.

## Example Row

```text
9352408b09232a25	<div style="font-size:1.2em;color:#2e9d5c;margin-bottom:0.8em">Etwas herstellen oder machen.</div><div>»›Du sollst keine Maschine nach dem Bild des Geistes eines Menschen {{c1::fertigen}}‹«, zitierte Paul.</div>	<b>fertigen</b><br><span style="opacity:0.85">EN: to manufacture, to make<br>PL: wytwarzać, produkować</span>	kindle::der-wuestenplanet
```
