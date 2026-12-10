import unittest

from subtitle_toolkit import Cue, StyleGuide, Track, check
from subtitle_toolkit.qa import display_width, reading_chars


class TestHelpers(unittest.TestCase):
    def test_display_width(self):
        self.assertEqual(display_width("数据中心"), 4)
        self.assertEqual(display_width("AWS"), 1.5)
        self.assertEqual(display_width("你好，AI"), 4)

    def test_reading_chars_ignores_punctuation(self):
        self.assertEqual(reading_chars("你好，世界！"), 4)


class TestCheck(unittest.TestCase):
    def test_clean_track_passes(self):
        t = Track([Cue(0, 2000, "你好"), Cue(2200, 4000, "再见")])
        r = check(t)
        self.assertEqual(r.issues, [])
        self.assertEqual(r.pass_rate, 1.0)

    def test_finds_each_issue_type(self):
        t = Track([
            Cue(0, 3000, "进入机房前，请先佩戴好防静电手环并确认设备断电"),  # too wide
            Cue(2900, 3300, "好的好的好的"),                              # overlap above; short; fast
            Cue(3320, 12000, "一\n二\n三"),                               # gap small above; 3 lines; too long
        ])
        r = check(t, StyleGuide())
        found = set(r.counts())
        self.assertEqual(found, {
            "line_too_long", "overlap", "too_short", "reading_speed",
            "gap_too_small", "too_many_lines", "too_long",
        })
        self.assertEqual(r.cues_with_issues, 3)
        self.assertEqual(r.pass_rate, 0.0)

    def test_tags_not_counted(self):
        t = Track([Cue(0, 2000, "<i>你好</i>"), Cue(2200, 4000, "{\\an8}再见")])
        self.assertEqual(check(t).issues, [])

    def test_empty_track(self):
        self.assertEqual(check(Track()).pass_rate, 1.0)


if __name__ == "__main__":
    unittest.main()
