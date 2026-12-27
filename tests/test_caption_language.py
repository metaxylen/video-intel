import unittest
from types import SimpleNamespace

from video_intel.acquisition import ydl_captions
from youtube_transcript.transcript import _select_transcript


def track(text):
    return [{"ext": "vtt", "data": f"WEBVTT\n\n00:00.000 --> 00:01.000\n{text}\n"}]


def listed(code, generated=False):
    return SimpleNamespace(language_code=code, is_generated=generated)


class TestRegionVariants(unittest.TestCase):
    """A video tagged "en-US" often offers its captions as plain "en"."""

    def test_youtube_listing_falls_back_to_the_same_language(self):
        chosen = _select_transcript([listed("ar"), listed("en")], ["en-US"])
        self.assertEqual(chosen.language_code, "en")

    def test_exact_variant_wins_over_sibling(self):
        chosen = _select_transcript([listed("pt-BR"), listed("pt-PT")], ["pt-PT"])
        self.assertEqual(chosen.language_code, "pt-PT")

    def test_ydl_tracks_fall_back_to_the_same_language(self):
        info = {"language": "en-US", "subtitles": {"ar": track("a"), "en": track("e")}}
        self.assertEqual(ydl_captions(info, [])["language"], "en")


class TestPreferenceBeforeSource(unittest.TestCase):
    def test_requested_automatic_track_beats_manual_translation(self):
        info = {"subtitles": {"ar": track("a")}, "automatic_captions": {"en-orig": track("e")}}
        result = ydl_captions(info, ["en"])
        self.assertEqual((result["source"], result["language"]), ("captions-auto", "en-orig"))

    def test_any_manual_track_is_still_used_when_nothing_matches(self):
        info = {"subtitles": {"ar": track("a")}}
        self.assertEqual(ydl_captions(info, ["de"])["language"], "ar")
