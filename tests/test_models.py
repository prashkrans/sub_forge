import pytest

from subtitler.models import Word, apply_text_edits, flatten, segments_from_dicts, segments_to_dicts, transcript_to_text

SEGS = [[Word(0, 500, "hello"), Word(500, 1000, "world")], [Word(2000, 2400, "second"), Word(2400, 3000, "line")]]


def test_text_roundtrip_keeps_everything():
    text = transcript_to_text(SEGS)
    assert text == "hello world\nsecond line"
    assert apply_text_edits(SEGS, text) == SEGS


def test_dict_roundtrip():
    assert segments_from_dicts(segments_to_dicts(SEGS)) == SEGS


def test_replaced_word_keeps_its_slot_and_neighbours_untouched():
    out = flatten(apply_text_edits(SEGS, "hello there\nsecond line"))
    assert out[1] == Word(500, 1000, "there")
    assert out[0] == SEGS[0][0] and out[2:] == SEGS[1]


def test_inserted_word_without_pause_shares_previous_words_slot():
    out = flatten(apply_text_edits(SEGS, "hello big world\nsecond line"))
    assert [w.text for w in out] == ["hello", "big", "world", "second", "line"]
    assert out[0].start == 0 and out[0].end == out[1].start and out[1].end == 500
    assert out[2] == Word(500, 1000, "world")


def test_inserted_word_uses_a_real_pause():
    out = flatten(apply_text_edits(SEGS, "hello world um\nsecond line"))
    assert out[2] == Word(1000, 2000, "um")
    assert out[1] == Word(500, 1000, "world") and out[3] == Word(2000, 2400, "second")


def test_one_word_replaced_by_two_splits_its_time():
    out = flatten(apply_text_edits(SEGS, "hello new york\nsecond line"))
    assert [w.text for w in out][:3] == ["hello", "new", "york"]
    assert out[1].start == 500 and out[2].end == 1000 and out[1].end == out[2].start


def test_deleting_words_drops_them():
    out = apply_text_edits(SEGS, "hello\nline")
    assert [w.text for w in flatten(out)] == ["hello", "line"]
    assert flatten(out)[1] == Word(2400, 3000, "line")


def test_inserted_word_at_start_borrows_from_next():
    out = flatten(apply_text_edits(SEGS, "oh hello world\nsecond line"))
    assert [w.text for w in out][:2] == ["oh", "hello"]
    assert out[0].start == 0 and out[1].end == 500
    assert out[0].end == out[1].start


def test_line_breaks_define_segments():
    out = apply_text_edits(SEGS, "hello\nworld second\n\nline")
    assert [[w.text for w in s] for s in out] == [["hello"], ["world", "second"], ["line"]]


def test_empty_text_gives_empty_transcript():
    assert apply_text_edits(SEGS, "   \n ") == []


def test_every_word_has_positive_duration_after_heavy_edit():
    out = flatten(apply_text_edits(SEGS, "a b c d e f g h i j k l m n o p"))
    assert len(out) == 16
    assert all(w.end > w.start for w in out)


def test_cannot_edit_empty_transcript():
    with pytest.raises(ValueError):
        apply_text_edits([], "new words")
