"""Convert transcript words between scripts: Devanagari -> Roman (Hinglish) and Latin -> Devanagari.

The ai4bharat models (and TensorFlow, which they drag in) are imported lazily on first use, so the app and
tests start fast and only pay the cost when a conversion is actually requested.
"""
from __future__ import annotations

import logging
import re
from functools import lru_cache
from typing import Callable, Iterable

from .models import Word

log = logging.getLogger(__name__)

DEVANAGARI_RE = re.compile(r"[ऀ-ॿ]")
LATIN_RE = re.compile(r"[A-Za-z]")
_EDGE_PUNCT = re.compile(r"^([^\wऀ-ॿ]*)(.*?)([^\wऀ-ॿ]*)$", re.S)

# Common ai4bharat Roman outputs mapped to the spellings people actually use in Hinglish
HINGLISH_FIXES = {
    "voe": "woh", "tou": "toh", "curr": "kar", "sakate": "sakte", "kii": "ki", "bhee": "bhi", "apane": "apne",
    "naheen": "nahi", "key": "ke", "kartaa": "karta", "thaa": "tha", "seey": "se", "taka": "tak", "they": "the",
    "haye": "hai", "jaba": "jab", "ack": "ek", "huun": "hoon", "joe": "jo", "apani": "apni", "hoe": "ho",
    "aapako": "aapko", "koee": "koi", "mugger": "magar", "loga": "log", "yeye": "yeh", "beach": "beech",
    "kaafee": "kaafi", "cumm": "kam", "rahate": "rahte", "doosari": "doosri", "mahenge": "mehenge", "humm": "hum",
    "vaalaa": "wala", "isamen": "isme", "milati": "milti", "milata": "milta", "discription": "description",
    "mutt": "mat", "bhoolana": "bhoolna", "pinn": "pinned", "renz": "range", "commend": "comment",
    "doongaa": "dunga", "rupies": "rupees", "vaze": "wajah", "paye": "pe", "sandhar": "shaandaar",
    "aggar": "agar", "karate": "karte", "leey": "le", "merey": "mere", "douload": "download", "isake": "iske",
    "abb": "ab", "liberary": "library", "koo": "ko", "julaai": "july", "gaee": "gayi", "pableek": "public",
    "insan": "insaan", "gayaa": "gaya", "kyuun": "kyun", "usa": "uss", "puuraa": "poora", "poolis": "police",
    "parr": "par", "ney": "ne", "sivil": "civil", "oee": "huyi", "thee": "thi", "dou": "do", "milaa": "mila",
    "honey": "honi", "kaa": "ka",
}


def split_punct(word: str) -> tuple[str, str, str]:
    """'"hello!"' -> ('"', 'hello', '!"')"""
    m = _EDGE_PUNCT.match(word)
    return (m.group(1), m.group(2), m.group(3)) if m else ("", word, "")


@lru_cache(maxsize=None)
def _indic_to_roman_engine():
    import argparse
    import torch
    # PyTorch >= 2.6 loads checkpoints with weights_only=True; the ai4bharat fairseq checkpoints pickle argparse.Namespace
    torch.serialization.add_safe_globals([argparse.Namespace])
    from ai4bharat.transliteration import XlitEngine
    return XlitEngine(src_script_type="indic", beam_width=4, rescore=False)


@lru_cache(maxsize=None)
def _roman_to_hindi_engine():
    import argparse
    import torch
    torch.serialization.add_safe_globals([argparse.Namespace])
    from ai4bharat.transliteration import XlitEngine
    return XlitEngine("hi", beam_width=4, rescore=False)


@lru_cache(maxsize=20000)
def devanagari_to_roman(core: str) -> str:
    out = _indic_to_roman_engine().translit_word(core, lang_code="hi", topk=1)[0].lower()
    return HINGLISH_FIXES.get(out, out)


@lru_cache(maxsize=20000)
def latin_to_devanagari(core: str) -> str:
    return _roman_to_hindi_engine().translit_word(core, topk=1)["hi"][0]


def convert_word(text: str, output_script: str, uppercase: bool = False,
                 to_roman: Callable[[str], str] = None, to_devanagari: Callable[[str], str] = None) -> str:
    to_roman = to_roman or devanagari_to_roman
    to_devanagari = to_devanagari or latin_to_devanagari
    pre, core, post = split_punct(text)
    if core:
        if output_script == "Roman (Hinglish)" and DEVANAGARI_RE.search(core):
            core = to_roman(core)
        elif output_script == "Devanagari" and LATIN_RE.search(core):
            core = to_devanagari(core)
    out = f"{pre}{core}{post}"
    return out.upper() if uppercase else out


def words_needing_model(words: Iterable[Word], output_script: str) -> set[str]:
    """Unique word cores that require a transliteration model call (used to drive a progress bar)."""
    pattern = {"Roman (Hinglish)": DEVANAGARI_RE, "Devanagari": LATIN_RE}.get(output_script)
    if pattern is None:
        return set()
    return {split_punct(w.text)[1] for w in words if pattern.search(split_punct(w.text)[1])}


def warm_up(cores: Iterable[str], output_script: str, progress: Callable[[Iterable], Iterable] = lambda x: x) -> None:
    fn = devanagari_to_roman if output_script == "Roman (Hinglish)" else latin_to_devanagari
    for core in progress(sorted(cores)):
        fn(core)


def convert_words(words: list[Word], output_script: str, uppercase: bool = False, **kw) -> list[Word]:
    return [Word(w.start, w.end, convert_word(w.text, output_script, uppercase, **kw)) for w in words]

