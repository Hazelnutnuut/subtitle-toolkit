import unittest

from subtitle_toolkit import Cue, Track, align_two_points, clean, shift
from subtitle_toolkit.transforms import clean_text


class TestShift(unittest.TestCase):
    def test_shift_forward_and_clamp(self):
        t = Track([Cue(500, 1500, "a"), Cue(3000, 4000, "b")])
        out = shift(t, -1000)
        self.assertEqual((out[0].start, out[0].end), (0, 500))
        self.assertEqual((out[1].start, out[1].end), (2000, 3000))


class TestAlign(unittest.TestCase):
    def test_two_point_fixes_offset_and_drift(self):
        # 25 fps -> 23.976 fps style drift plus a 2 s offset
        t = Track([Cue(10_000, 12_000, "a"), Cue(100_000, 102_000, "b")])
        out = align_two_points(t, 10_000, 12_000, 100_000, 106_000)
        self.assertEqual(out[0].start, 12_000)
        self.assertEqual(out[1].start, 106_000)
        # a point halfway between the anchors lands halfway between targets
        mid = align_two_points(Track([Cue(55_000, 55_000, "m")]), 10_000, 12_000, 100_000, 106_000)
        self.assertEqual(mid[0].start, 59_000)

    def test_same_anchor_rejected(self):
        with self.assertRaises(ValueError):
            align_two_points(Track(), 1, 2, 1, 3)


class TestClean(unittest.TestCase):
    def test_clean_text(self):
        self.assertEqual(clean_text("<i>欢迎  来到</i> 数据中心"), "欢迎来到数据中心")
        self.assertEqual(clean_text("{\\an8}Hello   world "), "Hello world")
        self.assertEqual(clean_text("Data 中心"), "Data 中心")   # keep space next to Latin text
        self.assertEqual(clean_text("<b>a</b>", strip_tags=False), "<b>a</b>")

    def test_clean_drops_empty_and_fixes_overlap(self):
        t = Track([
            Cue(3000, 5500, "第二句"),
            Cue(1000, 3200, "第一句"),   # out of order and overlapping
            Cue(6000, 6000, "  "),       # empty after cleaning
        ])
        out = clean(t, min_gap_ms=80)
        self.assertEqual([c.text for c in out], ["第一句", "第二句"])
        self.assertEqual(out[0].end, 2920)


if __name__ == "__main__":
    unittest.main()
