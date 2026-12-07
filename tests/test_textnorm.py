"""Tests for text normalization and Anki note stripping."""

import pytest
from textnorm import normalize, strip_note


class TestStripNote:
    def test_empty_string(self):
        assert strip_note("") == ""
        assert strip_note("   ") == ""

    def test_plain_text(self):
        assert strip_note("Einfacher Satz.") == "Einfacher Satz."

    def test_single_cloze(self):
        assert strip_note("Das ist ein {{c1::Beispiel}}.") == "Das ist ein Beispiel."

    def test_cloze_with_hint(self):
        assert strip_note("Das ist ein {{c1::Beispiel::Hinweis}}.") == "Das ist ein Beispiel."

    def test_multiple_clozes(self):
        raw = "{{c1::Der Hund}} bellte {{c2::laut::wie?}}."
        assert strip_note(raw) == "Der Hund bellte laut."

    def test_html_tags_removal(self):
        raw = "<p>Erste Zeile.</p><br><div>Zweite Zeile mit <b>Fettung</b>.</div>"
        assert strip_note(raw) == "Erste Zeile. Zweite Zeile mit Fettung."

    def test_html_entities(self):
        raw = "Wort1&nbsp;&amp;&nbsp;Wort2 &quot;Zitat&quot; &lt;3"
        assert strip_note(raw) == 'Wort1 & Wort2 "Zitat" <3'

    def test_combined_html_and_cloze(self):
        raw = "<div>Er sagte: {{c1::„Guten Morgen!“::Begrüßung}}</div>"
        assert strip_note(raw) == "Er sagte: „Guten Morgen!“"

    def test_sound_tag_removal(self):
        raw = "<div>Er sagte Hallo.</div>[sound:elevenlabs_2026-11-01t14_38_49.mp3]"
        assert strip_note(raw) == "Er sagte Hallo."


class TestNormalize:
    def test_empty_string(self):
        assert normalize("") == ""
        assert normalize("   ") == ""

    def test_lowercase(self):
        assert normalize("HALLO WELT") == "hallo welt"

    def test_collapse_whitespace(self):
        assert normalize("  Hallo   \t\n  Welt!  \n") == "hallo welt"

    def test_ascii_quotes_and_punctuation(self):
        assert normalize('"Hello, world!" It\'s nice: 10/10.') == "hello world it s nice 10 10"

    def test_german_quotes(self):
        assert normalize("„Guten Tag“, sagte er.") == "guten tag sagte er"
        assert normalize("»Auf Wiedersehen!«") == "auf wiedersehen"

    def test_english_curly_quotes(self):
        assert normalize("“Double quotes” and ‘single quotes’") == "double quotes and single quotes"

    def test_umlauts_and_eszett(self):
        # Ä, Ö, Ü should become lowercase ä, ö, ü; ß should remain ß
        assert normalize("Über Öfen und Äpfel in der Schlossstraße") == "über öfen und äpfel in der schlossstraße"
        assert normalize("Groß und GROSS") == "groß und gross"

    def test_nfkc_normalization(self):
        # Combining diaeresis decomposed form: u + \u0308 -> ü
        decomposed = "u\u0308ber"
        assert normalize(decomposed) == "über"
        # Ligature ﬁ -> fi
        ligature = "ﬁnde"
        assert normalize(ligature) == "finde"

    def test_dashes_and_ellipses(self):
        assert normalize("Wort – Gedankenstrich — noch einer…") == "wort gedankenstrich noch einer"


class TestCombinedPipeline:
    def test_anki_field_to_normalized(self):
        raw_anki = (
            "<div>Er sagte: „{{c1::Übermorgen::wann}} fahren wir "
            "nach Köln!“&nbsp;&amp;&nbsp;lächelte.</div>"
        )
        stripped = strip_note(raw_anki)
        assert stripped == "Er sagte: „Übermorgen fahren wir nach Köln!“ & lächelte."
        assert normalize(stripped) == "er sagte übermorgen fahren wir nach köln lächelte"
