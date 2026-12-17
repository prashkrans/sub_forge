"""Transcript data model, plus mapping user edits in the transcript text box back onto word timings."""
from __future__ import annotations

import difflib
from dataclasses import asdict, dataclass

MIN_WORD_MS = 40
MIN_GAP_FOR_INSERT_MS = 150


@dataclass
class Word:
    start: int  # milliseconds
    end: int    # milliseconds
    text: str

    def to_dict(self) -> dict:
        return asdict(self)

    @staticmethod
    def from_dict(d: dict) -> "Word":
        return Word(int(d["start"]), int(d["end"]), str(d["text"]))


Segments = list[list[Word]]


def segments_to_dicts(segments: Segments) -> list[list[dict]]:
    return [[w.to_dict() for w in seg] for seg in segments]


def segments_from_dicts(data: list[list[dict]]) -> Segments:
    return [[Word.from_dict(d) for d in seg] for seg in data]


def flatten(segments: Segments) -> list[Word]:
    return [w for seg in segments for w in seg]


def transcript_to_text(segments: Segments) -> str:
    """One whisper segment per line, words separated by single spaces."""
    return "\n".join(" ".join(w.text for w in seg) for seg in segments if seg)


def _distribute(tokens: list[str], start: int, end: int) -> list[Word]:
    """Split [start, end] across tokens proportionally to their character length."""
    end = max(end, start + MIN_WORD_MS * len(tokens))
    weights = [max(len(t), 1) for t in tokens]
    total = sum(weights)
    words, cursor, acc = [], start, 0
    for tok, wt in zip(tokens, weights):
        acc += wt
        nxt = start + round((end - start) * acc / total)
        words.append(Word(cursor, nxt, tok))
        cursor = nxt
    return words


def apply_text_edits(segments: Segments, text: str) -> Segments:
    """Re-time an edited transcript.

    Unchanged words keep their timestamps. Replaced spans share the time of the words they replace.
    Inserted words borrow time from a neighbour. Deleted words are dropped. Line breaks in `text`
    define the new segments.
    """
    old = flatten(segments)
    lines = [line.split() for line in text.splitlines()]
    new_tokens = [(li, tok) for li, toks in enumerate(lines) for tok in toks]
    if not new_tokens:
        return []
    if not old:
        raise ValueError("Cannot apply edits to an empty transcript")

    timed: list[Word | None] = [None] * len(new_tokens)
    matcher = difflib.SequenceMatcher(a=[w.text for w in old], b=[t for _, t in new_tokens], autojunk=False)
    for op, i1, i2, j1, j2 in matcher.get_opcodes():
        if op == "equal":
            for k in range(i2 - i1):
                w = old[i1 + k]
                timed[j1 + k] = Word(w.start, w.end, new_tokens[j1 + k][1])
        elif op == "replace":
            toks = [t for _, t in new_tokens[j1:j2]]
            for k, w in enumerate(_distribute(toks, old[i1].start, old[i2 - 1].end)):
                timed[j1 + k] = w
        # "insert" handled below; "delete" simply drops the old words

    # Fill runs of inserted words by sharing time with the previous (or next) timed word
    j = 0
    while j < len(timed):
        if timed[j] is not None:
            j += 1
            continue
        k = j
        while k < len(timed) and timed[k] is None:
            k += 1
        run = [t for _, t in new_tokens[j:k]]
        left = timed[j - 1] if j > 0 else None
        right = timed[k] if k < len(timed) else None
        if left and right and right.start - left.end >= MIN_GAP_FOR_INSERT_MS * len(run):
            timed[j:k] = _distribute(run, left.end, right.start)  # a real pause: put the new words there
        elif j > 0:
            left = timed[j - 1]
            group = _distribute([left.text] + run, left.start, left.end)
            timed[j - 1:k] = group
        else:
            right = timed[k]  # k < len: at least one old word must survive or be replaced
            if right is None:
                raise ValueError("Unexpected: no timed word to anchor inserted text")
            group = _distribute(run + [right.text], right.start, right.end)
            timed[j:k + 1] = group
        j = k

    result: Segments = [[] for _ in lines]
    for (li, _), w in zip(new_tokens, timed):
        result[li].append(w)
    return [seg for seg in result if seg]
