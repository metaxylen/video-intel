import unittest

from youtube_transcript.markdown import CaptionSegment, merge_captions


class TestMergeCaptions(unittest.TestCase):
    def test_merges_into_paragraphs(self):
        segments = [
            CaptionSegment(0.0, "Hello"),
            CaptionSegment(0.5, "world."),
            CaptionSegment(5.0, "New paragraph here."),
        ]
        text = merge_captions(segments, include_timestamps=False, pause_threshold=2.0)
        self.assertEqual(text, "Hello world.\nNew paragraph here.")

    def test_dedupes_overlap(self):
        segments = [
            CaptionSegment(0.0, "the quick brown"),
            CaptionSegment(1.0, "brown fox jumps"),
        ]
        text = merge_captions(segments)
        self.assertEqual(text, "the quick brown fox jumps")

    def test_timestamps(self):
        segments = [
            CaptionSegment(65.0, "One"),
            CaptionSegment(66.0, "two."),
        ]
        text = merge_captions(segments, include_timestamps=True)
        self.assertTrue(text.startswith("[01:05] One two."))

    def test_skips_duplicate_line(self):
        segments = [
            CaptionSegment(0.0, "same line"),
            CaptionSegment(1.0, "same line"),
        ]
        text = merge_captions(segments)
        self.assertEqual(text, "same line")

    def test_overlap_never_splits_a_word(self):
        segments = [CaptionSegment(0.0, "We like apples"), CaptionSegment(1.0, "some more of them")]
        self.assertEqual(merge_captions(segments), "We like apples some more of them")

    def test_keeps_short_line_found_inside_an_earlier_word(self):
        segments = [CaptionSegment(0.0, "Do you know"), CaptionSegment(1.0, "no")]
        self.assertEqual(merge_captions(segments), "Do you know no")

    def test_drops_repeated_words_regardless_of_case(self):
        segments = [CaptionSegment(0.0, "we go To The"), CaptionSegment(1.0, "to the park")]
        self.assertEqual(merge_captions(segments), "we go To The park")

    def test_dash_at_a_pause_does_not_glue_words(self):
        segments = [CaptionSegment(0.0, "you know\u2014"), CaptionSegment(1.0, "it works")]
        self.assertEqual(merge_captions(segments), "you know\u2014 it works")

    def test_joins_a_word_split_with_a_hyphen(self):
        segments = [CaptionSegment(0.0, "an exam-"), CaptionSegment(1.0, "ple here")]
        self.assertEqual(merge_captions(segments), "an example here")
