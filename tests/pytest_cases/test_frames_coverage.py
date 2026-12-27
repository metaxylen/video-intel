"""Frame selection, including one run against the real ffmpeg when it is installed."""

import json
import shutil
import subprocess
from unittest.mock import MagicMock, patch

import pytest

from video_intel import frames


def test_spread_keeps_both_ends_of_a_cut_heavy_opening():
    times = [float(t) for t in range(20)] + [300.0, 600.0]
    chosen = frames.spread(times, 4)
    assert len(chosen) == 4 and chosen[0] == 0.0 and chosen[-1] == 600.0 and 300.0 in chosen


def test_spread_returns_everything_under_the_limit():
    assert frames.spread([1.0, 2.0], 24) == [1.0, 2.0]
    assert frames.spread([1.0, 2.0, 3.0], 1) == [1.0]


@pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="ffmpeg is not installed")
def test_capped_frames_reach_the_end_of_the_video(tmp_path):
    video = tmp_path / "synthetic.mp4"
    subprocess.run(["ffmpeg", "-nostdin", "-loglevel", "error", "-f", "lavfi",
                    "-i", "testsrc=size=320x240:rate=5:duration=60", "-pix_fmt", "yuv420p", str(video)],
                   check=True, timeout=60)
    run = tmp_path / "run"
    run.mkdir()
    (run / "meta.json").write_text(json.dumps({"webpage_url": "https://example.com/video"}))

    def download(options):
        ydl = MagicMock()
        ydl.__enter__.return_value = ydl
        target = options["outtmpl"].replace("%(ext)s", "mp4")
        ydl.extract_info.side_effect = lambda url, download: shutil.copyfile(video, target)
        ydl.prepare_filename.return_value = target
        return ydl

    with patch.object(frames, "_youtube_dl", side_effect=download):
        records = frames.extract_frames(run, max_frames=4, every=5)
    times = [record["t"] for record in records]
    assert len(times) == 4 and times[0] == 0 and times[-1] >= 55
    assert all((run / record["path"]).is_file() for record in records)
