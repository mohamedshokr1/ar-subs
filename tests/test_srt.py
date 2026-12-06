import unittest

from arsubs.srt import Segment, build, format_time, merge_short, wrap


class TestTime(unittest.TestCase):
    def test_zero(self):
        self.assertEqual(format_time(0), "00:00:00,000")

    def test_rounding(self):
        self.assertEqual(format_time(3.7599), "00:00:03,760")

    def test_hours(self):
        self.assertEqual(format_time(3661.5), "01:01:01,500")

    def test_negative_is_clamped(self):
        self.assertEqual(format_time(-2), "00:00:00,000")


class TestWrap(unittest.TestCase):
    def test_short_line_stays(self):
        self.assertEqual(wrap("بسم الله الرحمن الرحيم", 42), "بسم الله الرحمن الرحيم")

    def test_long_line_splits(self):
        text = " ".join(["كلمة"] * 30)
        result = wrap(text, 20)
        self.assertEqual(len(result.split("\n")), 2)


class TestMerge(unittest.TestCase):
    def test_short_segment_glued_to_next(self):
        segments = [Segment(0.0, 0.3, "طيب"), Segment(0.4, 3.0, "الكلام اللي بعده")]
        merged = merge_short(segments)
        self.assertEqual(len(merged), 1)
        self.assertEqual(merged[0].text, "طيب الكلام اللي بعده")

    def test_normal_segments_untouched(self):
        segments = [Segment(0.0, 2.0, "أول"), Segment(2.5, 5.0, "تاني")]
        self.assertEqual(len(merge_short(segments)), 2)


class TestBuild(unittest.TestCase):
    def test_numbering_and_format(self):
        out = build([Segment(1.0, 2.5, "أهلا"), Segment(3.0, 4.0, "بيك")])
        lines = out.strip().split("\n")
        self.assertEqual(lines[0], "1")
        self.assertEqual(lines[1], "00:00:01,000 --> 00:00:02,500")
        self.assertEqual(lines[2], "أهلا")
        self.assertEqual(lines[4], "2")

    def test_empty_segment_skipped(self):
        out = build([Segment(0.0, 1.0, "   "), Segment(1.0, 2.0, "بس")])
        self.assertEqual(out.count("-->"), 1)


if __name__ == "__main__":
    unittest.main()


class TestTidy(unittest.TestCase):
    def test_overlap_is_pushed_forward(self):
        from arsubs.srt import tidy

        fixed = tidy([Segment(0.0, 5.0, "أول"), Segment(4.0, 6.0, "تاني")])
        self.assertAlmostEqual(fixed[1].start, 5.0)
        self.assertAlmostEqual(fixed[1].end, 6.0)

    def test_no_overlap_left(self):
        from arsubs.srt import tidy

        fixed = tidy([Segment(0.0, 5.0, "أ"), Segment(4.0, 4.2, "ب"), Segment(4.1, 9.0, "ج")])
        for previous, current in zip(fixed, fixed[1:]):
            self.assertGreaterEqual(current.start, previous.end)
