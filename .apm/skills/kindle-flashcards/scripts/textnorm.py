"""Text normalization shared between Kindle clippings and Anki deck notes."""

import html
import re
import string
import unicodedata

_CLOZE_PATTERN = re.compile(r"\{\{c\d+::(.*?)(?:::([^}]*))?\}\}", re.DOTALL)
_SOUND_PATTERN = re.compile(r"\[sound:[^\]]+\]", re.IGNORECASE)
_BLOCK_TAGS_PATTERN = re.compile(
    r"</?(?:p|div|br|li|ol|ul|tr|table|h[1-6]|blockquote|hr)[^>]*>",
    re.IGNORECASE,
)
_REMAINING_TAGS_PATTERN = re.compile(r"<[^>]+>")
_SPACE_BEFORE_PUNCT = re.compile(r"\s+([,.:;!?])")


def _is_punct_or_quote(char: str) -> bool:
    return unicodedata.category(char).startswith("P") or char in string.punctuation


def normalize(s: str) -> str:
    """Normalize a string: NFKC, lowercase, strip quotes and punctuation, collapse whitespace."""
    if not s:
        return ""
    # 1. NFKC normalization
    s = unicodedata.normalize("NFKC", s)
    # 2. Lowercase
    s = s.lower()
    # 3. Strip quotes and punctuation by replacing with whitespace
    s = "".join(" " if _is_punct_or_quote(c) else c for c in s)
    # 4. Collapse whitespace
    return " ".join(s.split())


def strip_note(field: str) -> str:
    """Remove HTML tags/entities, audio tags, and unmask cloze deletions {{c1::x}} (or {{c1::x::hint}}) to x."""
    if not field:
        return ""
    # 0. Strip audio tags: [sound:filename.mp3]
    text = _SOUND_PATTERN.sub("", field)
    # 1. Unmask cloze deletions: {{c1::word}} or {{c1::word::hint}} -> word
    text = _CLOZE_PATTERN.sub(r"\1", text)
    # 2. Replace block-level HTML tags with space to preserve word separation
    text = _BLOCK_TAGS_PATTERN.sub(" ", text)
    # 3. Strip remaining inline tags (<b>, <i>, <span>, etc.) without inserting spaces
    text = _REMAINING_TAGS_PATTERN.sub("", text)
    # 4. Unescape HTML entities (&nbsp;, &amp;, etc.)
    text = html.unescape(text)
    # 5. Fix spaces before punctuation caused by removed elements
    text = _SPACE_BEFORE_PUNCT.sub(r"\1", text)
    # 6. Collapse extra whitespace
    return " ".join(text.split())
