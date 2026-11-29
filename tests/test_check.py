from ensync_check import Cue, Word, check, parse_text
from ensync_check.cues import format_timestamp, parse_timestamp

SRT = """1
00:00:01,000 --> 00:00:03,000
Hello there.

2
00:00:02,500 --> 00:00:03,000
This line is far too long to read in the time it is on screen at all.
"""

VTT = """WEBVTT

NOTE a comment

00:01.000 --> 00:03.000 align:start
<v Mayor>Good evening, everyone.
"""


def rules(issues):
    return {i.rule for i in issues}


def test_parse_srt_and_vtt():
    srt = parse_text(SRT)
    assert [c.start for c in srt] == [1.0, 2.5]
    vtt = parse_text(VTT)
    assert len(vtt) == 1 and vtt[0].lines == ["Good evening, everyone."]


def test_timestamps_round_trip():
    assert parse_timestamp("01:02:03,450") == 3723.45
    assert format_timestamp(3723.45) == "01:02:03.450"


def test_clean_cue_has_no_errors():
    assert check(parse_text(VTT)) == []


def test_flags_overlap_speed_length():
    found = rules(check(parse_text(SRT)))
    assert {"timing.overlap", "reading.too_fast", "layout.line_too_long",
            "timing.too_short"} <= found


def test_low_confidence_words():
    cue = Cue(1, 0, 2, ["the Pomona council"],
              words=[Word("the", 0.99), Word("Pomona", 0.31), Word("council", 0.9)])
    issues = check([cue])
    assert [i.message for i in issues] == ["review: Pomona"]
