### Execution sequence

```mermaid
sequenceDiagram
    autonumber
    actor User as User
    participant Agent as Agent / LLM
    participant DiffScript as scripts/diff.py
    participant Anki as AnkiConnect / SQLite
    participant Clippings as My Clippings.txt
    participant DeckFile as deck.txt
    participant GitHub as GitHub (PR)
    participant GHA as GitHub Actions
    participant Release as GitHub Releases

    User->>Agent: Request new flashcards for deck
    Agent->>Agent: Create feature branch (feat/add-flashcards-...)
    Agent->>DiffScript: Execute diff.py with clippings and deck name
    DiffScript->>Anki: Query existing deck cards
    Anki-->>DiffScript: Existing sentences
    DiffScript->>Clippings: Parse and drop overlapping highlights
    DiffScript->>DiffScript: Filter duplicates (exact and containment)
    DiffScript-->>Agent: Output new-highlights.json and summary counts
    Agent->>Agent: Load styling rules & generate cloze cards
    Agent->>DeckFile: Append new flashcards to deck.txt
    Agent->>Agent: Remove temporary new-highlights.json
    Agent->>GitHub: Commit, push branch & create Pull Request
    GitHub-->>User: Pull Request ready for review
    User->>GitHub: Review cards and merge PR to main
    GitHub->>GHA: Trigger release workflow on push to main
    GHA->>GHA: Compute next semantic version (starts at v0.1.0)
    GHA->>Release: Tag commit & publish Release with deck.txt asset
```
