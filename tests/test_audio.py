import unittest
from unittest import mock

from arsubs import audio


class TestOffsets(unittest.TestCase):
    def test_offsets_add_up(self):
        with mock.patch.object(audio, "duration", side_effect=[10.0, 10.0, 4.5]):
            offsets = audio.plan_offsets(["a.wav", "b.wav", "c.wav"])
        self.assertEqual(offsets, [0.0, 10.0, 20.0])

    def test_single_part(self):
        with mock.patch.object(audio, "duration", return_value=7.0):
            self.assertEqual(audio.plan_offsets(["a.wav"]), [0.0])


class TestTools(unittest.TestCase):
    def test_missing_ffmpeg_raises(self):
        with mock.patch("shutil.which", return_value=None):
            with self.assertRaises(audio.AudioError):
                audio.check_tools()

    def test_ffmpeg_present(self):
        with mock.patch("shutil.which", return_value="/usr/bin/ffmpeg"):
            audio.check_tools()


if __name__ == "__main__":
    unittest.main()
