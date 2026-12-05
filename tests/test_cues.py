import unittest

from arsubs.cues import from_segments, from_words
from arsubs.providers import Word
from arsubs.srt import Segment


class TestFromWords(unittest.TestCase):
    def test_long_pause_starts_new_cue(self):
        words = [
            Word(0.0, 0.4, "أول"),
            Word(0.5, 0.9, "كلام"),
            Word(2.5, 2.9, "بعد"),
            Word(3.0, 3.4, "سكتة"),
        ]
        cues = from_words(words, pause=0.7)
        self.assertEqual(len(cues), 2)
        self.assertEqual(cues[0].text, "أول كلام")
        self.assertAlmostEqual(cues[0].start, 0.0)
        self.assertAlmostEqual(cues[0].end, 0.9)
        self.assertEqual(cues[1].text, "بعد سكتة")

    def test_max_duration_cuts(self):
        words = [Word(i * 1.0, i * 1.0 + 0.9, f"ك{i}") for i in range(20)]
        cues = from_words(words, max_duration=3.0)
        self.assertTrue(all(cue.end - cue.start <= 4.0 for cue in cues))
        self.assertGreater(len(cues), 4)

    def test_max_chars_cuts(self):
        words = [Word(i * 0.5, i * 0.5 + 0.4, "كلمة") for i in range(30)]
        cues = from_words(words, max_chars=20)
        self.assertTrue(all(len(cue.text) <= 25 for cue in cues))


class TestFromSegments(unittest.TestCase):
    def test_short_segment_kept(self):
        cues = from_segments([Segment(0.0, 4.0, "جملة قصيرة")])
        self.assertEqual(len(cues), 1)
        self.assertEqual(cues[0].text, "جملة قصيرة")

    def test_long_segment_split(self):
        text = " ".join(f"كلمة{i}" for i in range(40))
        cues = from_segments([Segment(0.0, 40.0, text)], max_duration=7.0)
        self.assertGreater(len(cues), 3)
        for cue in cues:
            self.assertLessEqual(cue.end - cue.start, 7.5)
            self.assertGreater(cue.end, cue.start)


if __name__ == "__main__":
    unittest.main()
