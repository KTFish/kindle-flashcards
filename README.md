<div align="center">

<img src="docs/assets/logo.png" alt="Kindle Flashcards — Kindle highlights to Anki flashcards" width="280">

<h1>Kindle Flashcards</h1>

<p><strong>Transform your Kindle highlights into Anki flashcards.</strong></p>

<p>
  An APM agent skill that deduplicates Kindle highlights against Anki,<br>
  generates styled cloze flashcards, and opens a PR in your per-deck repository.
</p>

<p>
  <img alt="Python 3.13+" src="https://img.shields.io/python/required-version-toml?tomlFilePath=https%3A%2F%2Fraw.githubusercontent.com%2FKTFish%2Fkindle-flashcards%2Fmain%2Fpyproject.toml&logo=python&logoColor=white&color=3776AB">
  <img alt="APM 0.35.1" src="https://img.shields.io/badge/apm-0.35.1-0078D4">
  <img alt="GitHub Tag" src="https://img.shields.io/github/v/tag/KTFish/kindle-flashcards?label=version&color=c92a2a">
  <img alt="AnkiConnect" src="https://img.shields.io/badge/anki-AnkiConnect-0369a1">
  <a href="https://ktfish.github.io/projects/kindle-flashcards/index.html#0"><img alt="Slides" src="https://img.shields.io/badge/slides-presentation-e03131"></a>
</p>

<p>
  <a href="#install">Install</a> ·
  <a href="#workflow-overview">Workflow</a> ·
  <a href="#prompt-the-agent">Prompt</a> ·
  <a href="#examples">Examples</a> ·
  <a href="docs/detailed_flow.md">Detailed flow</a> ·
  <a href="https://ktfish.github.io/projects/kindle-flashcards/index.html#0">Slides</a>
</p>

</div>

---

## Install

### 1. Per-deck repository

Create a dedicated per-Anki-deck repository (e.g. `my-anki-deck`) for version tracking and GitHub releases, then initialize it with [APM](https://microsoft.github.io/apm/quickstart/#1-install-apm):

```sh
apm init
```

### 2. Skill

Install this package in your deck repository (`apm install` deploys the skill directly; `apm compile` is not needed):

```sh
apm install KTFish/kindle-flashcards
```

### 3. Anki add-on

Install [AnkiConnect](https://ankiweb.net/shared/info/2055492159) to read existing cards while Anki is running:

1. In Anki: **Tools** → **Add-ons** → **Get Add-ons...**
2. Paste code `2055492159`, click **OK**, and restart Anki.

## Usage

### Workflow overview

```mermaid
---
config:
  look: handDrawn
  theme: base
  themeVariables:
    fontFamily: "Chalkboard SE, Comic Sans MS, system-ui, sans-serif"
    primaryColor: "#fbf9f4"
    primaryBorderColor: "#1a1a1a"
    primaryTextColor: "#1a1a1a"
    lineColor: "#1a1a1a"
    edgeLabelBackground: "#ffffff"
    tertiaryColor: "#fbf9f4"
---
flowchart TD
    subgraph kindle["Kindle"]
        direction LR
        KindleDevice(["Kindle device"]):::kindle
        Clippings[("My Clippings.txt")]:::kindle
        KindleDevice -->|"via USB-C"| Clippings
    end

    subgraph anki["Anki app"]
        direction LR
        AnkiDeck[("Deck collection")]:::anki
        AnkiConnect("AnkiConnect"):::anki
        AnkiDeck -.->|"read cards"| AnkiConnect
    end

    subgraph skill["Skill"]
        direction LR
        DiffLogic("Extract and deduplicate"):::skill
        GenerateCards("Generate flashcards"):::skill
        DiffLogic --> GenerateCards
    end

    subgraph repo["Per-deck repo"]
        direction LR
        PullRequest("Pull request"):::repo
        MainBranch("Main branch"):::repo
        Release(["GitHub release"]):::repo
        PullRequest -->|"review and merge"| MainBranch
        MainBranch -->|"GitHub Actions"| Release
    end

    kindle -->|"extract highlights"| skill
    anki -.->|"existing cards"| skill
    skill -->|"open PR"| repo
    repo -->|"download and import"| anki

    classDef kindle fill:#fff9db,stroke:#1a1a1a,stroke-width:2px,color:#1a1a1a
    classDef skill fill:#fee2e2,stroke:#e03131,stroke-width:2px,color:#1a1a1a
    classDef repo fill:#ede9fe,stroke:#6d28d9,stroke-width:2px,color:#1a1a1a
    classDef anki fill:#e0f2fe,stroke:#0369a1,stroke-width:2px,color:#1a1a1a

    style kindle fill:#fbf9f4,stroke:#1a1a1a,stroke-width:1.5px,stroke-dasharray:5 5,color:#1a1a1a
    style skill fill:#fbf9f4,stroke:#e03131,stroke-width:1.5px,stroke-dasharray:5 5,color:#1a1a1a
    style repo fill:#fbf9f4,stroke:#6d28d9,stroke-width:1.5px,stroke-dasharray:5 5,color:#1a1a1a
    style anki fill:#fbf9f4,stroke:#0369a1,stroke-width:1.5px,stroke-dasharray:5 5,color:#1a1a1a
```

See [docs/detailed_flow.md](docs/detailed_flow.md) for the full execution sequence.

### Prompt the agent

In your dedicated deck repository, ask your AI assistant:

> "Open a PR with update for Der Wustenplanet book flashcards"

The agent creates a feature branch, runs the deduplication diff against your existing cards, appends styled cloze flashcards to `deck.txt`, and opens a Pull Request ready for your review.

## Examples

### Hierarchical deck architecture

You can organize generated flashcard decks under a unified parent container deck in Anki:

```mermaid
---
config:
  look: handDrawn
  theme: base
  themeVariables:
    fontFamily: "Chalkboard SE, Comic Sans MS, system-ui, sans-serif"
    primaryColor: "#ffffff"
    primaryBorderColor: "#1a1a1a"
    primaryTextColor: "#1a1a1a"
    lineColor: "#1a1a1a"
    edgeLabelBackground: "#ffffff"
---
flowchart TD
    ParentDeck("<b>language-generated</b><br/>Container deck"):::root
    SubdeckKindle("<b>kindle-highlights</b><br/>Reading highlights"):::kindle
    SubdeckOther("<b>other-skill</b><br/>Complementary cards"):::schreiben

    ParentDeck --> SubdeckKindle
    ParentDeck --> SubdeckOther

    classDef root fill:#ffffff,stroke:#1a1a1a,stroke-width:2.5px,color:#1a1a1a
    classDef kindle fill:#fff9db,stroke:#1a1a1a,stroke-width:2px,color:#1a1a1a
    classDef schreiben fill:#ede9fe,stroke:#6d28d9,stroke-width:2px,color:#1a1a1a
```

| Subdeck | Content | Skill | Storage repo |
| :--- | :--- | :--- | :--- |
| `language-generated::kindle-highlights` | Kindle reading highlights | `kindle-flashcards` | `my-anki-deck-kindle` |
| `language-generated::other-skill` | Complementary flashcards | `<other-skill>` | `my-anki-deck-other` |

---

> [!NOTE]
> **Canonical Package Architecture:** Always use APM (`.apm/`) as the single canonical source of truth for skills in this repository. Skill primitives, references, and scripts are authored in `.apm/skills/kindle-flashcards/` and installed into target agent environments via `apm install`.

---

<div align="center">

<img src="docs/assets/heatmap.svg" alt="Anki review heatmap" width="760">

<p><strong><em>Run apm install and enjoy the flashcards from your favourite books!</em></strong></p>

</div>
