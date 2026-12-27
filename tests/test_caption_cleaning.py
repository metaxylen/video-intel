import unittest

from video_intel.captions import clean_text, parse_vtt


class TestRawAmpersand(unittest.TestCase):
    """HTMLParser holds back a trailing "&..." until it is closed."""

    def test_line_keeps_a_raw_ampersand_near_its_end(self):
        for line in ("AT&T", "we do R&D", "salt &"):
            self.assertEqual(clean_text(line), line)

    def test_tags_and_escaped_entities_are_still_handled(self):
        self.assertEqual(clean_text("<c>Q&amp;A</c> time"), "Q&A time")

    def test_vtt_cue_with_a_raw_ampersand_is_not_dropped(self):
        payload = "WEBVTT\n\n00:00.000 --> 00:01.000\nwe do R&D\n"
        self.assertEqual([segment["text"] for segment in parse_vtt(payload)], ["we do R&D"])
