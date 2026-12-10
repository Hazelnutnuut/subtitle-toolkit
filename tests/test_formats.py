import unittest

from subtitle_toolkit import Cue, Track, parse_srt, parse_vtt, to_srt, to_vtt
from subtitle_toolkit.formats import SubtitleParseError

SRT = "\ufeff" + """1
00:00:01,000 --> 00:00:02,500
你好

2
00:01:02,05 --> 01:00:00,000
第一行
第二行
"""


class TestFormats(unittest.TestCase):
    def test_parse_srt(self):
        t = parse_srt(SRT)
        self.assertEqual(len(t), 2)
        self.assertEqual(t[0], Cue(1000, 2500, "你好"))
        self.assertEqual(t[1].start, 62_050)          # ",05" means 50 ms
        self.assertEqual(t[1].end, 3_600_000)
        self.assertEqual(t[1].text, "第一行\n第二行")

    def test_srt_round_trip(self):
        t = parse_srt(SRT)
        self.assertEqual(parse_srt(to_srt(t)).cues, t.cues)

    def test_srt_vtt_round_trip(self):
        t = parse_srt(SRT)
        vtt = to_vtt(t)
        self.assertTrue(vtt.startswith("WEBVTT"))
        self.assertIn("00:00:01.000 --> 00:00:02.500", vtt)
        self.assertEqual(parse_vtt(vtt).cues, t.cues)

    def test_vtt_short_timestamps_and_notes(self):
        vtt = "WEBVTT\n\nNOTE a comment\n\n00:01.000 --> 00:02.000\nHi\n"
        self.assertEqual(parse_vtt(vtt).cues, [Cue(1000, 2000, "Hi")])

    def test_vtt_requires_header(self):
        with self.assertRaises(SubtitleParseError):
            parse_vtt("00:01.000 --> 00:02.000\nHi\n")

    def test_end_before_start_is_rejected(self):
        with self.assertRaises(SubtitleParseError):
            parse_srt("1\n00:00:05,000 --> 00:00:01,000\nbad\n")

    def test_crlf_line_endings(self):
        t = parse_srt(SRT.replace("\n", "\r\n"))
        self.assertEqual(len(t), 2)

    def test_empty_track_writes(self):
        self.assertEqual(to_srt(Track()), "")


if __name__ == "__main__":
    unittest.main()
