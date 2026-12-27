# video-intel

Turn a video link from **YouTube, Instagram, X/Twitter or TikTok** (or any single-video [yt-dlp](https://github.com/yt-dlp/yt-dlp) site) into a timestamped transcript, frame images and a fact-check report.

![A claim from a report: verdict, rating, timestamp, quote and the source it was checked against](docs/assets/report-claim.png)

<sub>From a real run on the 19-second video [Me at the zoo](https://www.youtube.com/watch?v=jNQXAC9IVRw). The tool fetched the captions and rendered the page; an AI agent wrote the analysis.</sub>

## How it works

```mermaid
flowchart TD
    URL[Video link] --> Fetch["video-intel fetch<br/>captions, else local Whisper"]
    Fetch --> Dir["Run directory<br/>transcript, metadata, frames"]
    Dir --> Agent["Agent writes analysis.json<br/>and checks claims on the web"]
    Agent --> Report["video-intel report<br/>validates and renders HTML + Markdown"]
```

The command-line tool does the deterministic work (download, transcribe, validate, render) and its tests run offline. The agent does the judgement: analysis, research and verdicts.

- **Transcript:** platform captions first. Without them the audio is transcribed on your machine with [mlx-whisper](https://github.com/ml-explore/mlx-examples/tree/main/whisper) (`whisper-large-v3-turbo`, Apple Silicon), with no API key.
- **Frames:** scene-change keyframes, so an agent can read slides, code and on-screen text.
- **Report:** a single self-contained HTML file and a Markdown file.
- **Claude skill included:** [`skills/video-analysis`](skills/video-analysis/SKILL.md).

## Install

Requirements: Python 3.11+, `ffmpeg` on `PATH` (`brew install ffmpeg`), Apple Silicon for local transcription.

```bash
uv tool install --editable '.[asr]' --force     # from a checkout
# or
uv tool install 'video-intel[asr] @ git+https://github.com/metaxylen/video-intel.git'
```

Check the setup (no network, no downloads):

```bash
video-intel doctor
```

## Quick start

```bash
video-intel fetch --lang tr,en "https://www.youtube.com/watch?v=VIDEO_ID"
video-intel fetch --frames "https://www.instagram.com/reel/SHORTCODE/"
video-intel fetch --file urls.txt                   # one URL per line, # comments allowed
video-intel fetch --start 01:10 --end 02:30 URL     # only a window of a long video
video-intel report ~/video-reports/2026-11-15-youtube-title     # after analysis.json is written
video-intel report --compare ~/video-reports/2026-11-15-compare-topic/compare.json
```

Each URL prints exactly one line on stdout, `OK <url> -> <run_dir>` or `FAIL <url> <CODE> <message>`, then `Summary:`. Diagnostics go to stderr. Exit status is 1 if any URL failed; later URLs still run.

### Verified platforms (live, 2026-11-15)

| Platform | Result |
|---|---|
| YouTube | captions in ~4 s; forced ASR ~20 s for a short clip |
| Instagram reel | anonymous audio track + ASR; old posts that expose only video-only formats return `NO_AUDIO` |
| X / Twitter | ASR |
| TikTok | ASR; some posts return `BLOCKED` for the IP |

## Run directory

<details>
<summary>Files each run writes</summary>

`fetch` publishes `YYYY-MM-DD-<platform>-<slug>/` under `--out`, `VIDEO_INTEL_OUT`, or `~/video-reports` (a numeric suffix on collisions; existing runs are never overwritten; failures leave nothing behind):

| File | Content |
|---|---|
| `meta.json` | id, title, uploader, upload date, duration, description, counts, platform |
| `transcript.json` | `source` (`captions-manual`, `captions-auto`, `asr`, `none`), `model`, `language`, `segments` `[{start, end, text}]`, optional `window` |
| `transcript.md` | readable transcript with `[mm:ss]` paragraphs and an ASR caveat |
| `frames/*.jpg`, `frames.json` | with `--frames` / `video-intel frames RUN_DIR`: 512 px JPEGs named by second, `[{t, path}]` |
| `analysis.json` | written by the agent (schema below) |
| `report.html`, `report.md` | written by `video-intel report` |

</details>

## Options

<details>
<summary>All flags</summary>

| Flag | Meaning |
|---|---|
| `--lang tr,en` | caption language preference (default: the video's original language) |
| `--asr auto\|force\|never` | ASR fallback policy; `--asr-lang auto\|tr\|en`; `--keep-audio` |
| `--frames` | also extract frames: scene changes `> 0.3` plus an interval fallback, at most 24, spread over the whole video |
| `--max-frames N`, `--every S`, `--keep-video` | on `video-intel frames RUN_DIR`: change the cap, the longest gap between frames, or keep the downloaded video |
| `--start T --end T` | focus window (SS, MM:SS, HH:MM:SS); timestamps stay relative to the full video |
| `--file urls.txt` | batch input |
| `--cookies-from-browser SPEC` | opt-in browser cookies, yt-dlp syntax `BROWSER[+KEYRING][:PROFILE][::CONTAINER]`; off by default because a logged-in session can get the account restricted |
| `--out DIR` | output root |

</details>

## Error codes

<details>
<summary>Error codes and next steps</summary>

| Code | Meaning / next step |
|---|---|
| `LOGIN_REQUIRED` | login/age/account gate; use browser cookies only with the account owner's permission |
| `RATE_LIMITED` | too many requests; retry later |
| `BLOCKED` | the platform blocks this IP; cookies or another network |
| `NO_AUDIO` | video served without an audio track; use `--frames` for on-screen text (with `--frames` the fetch continues with `source: "none"`) |
| `UNAVAILABLE` | removed, private or geo-restricted |
| `NO_TRANSCRIPT` | no captions and ASR disabled or not installed |

Invalid cookie specs are usage errors (exit 2).

</details>

## Analysis schema and reports

<details>
<summary>Schema, lenses and report features</summary>

The agent writes `analysis.json` against [`analysis.schema.json`](video_intel/schema/analysis.schema.json) (comparisons: [`compare.schema.json`](video_intel/schema/compare.schema.json)):

```json
{
  "schema_version": 1,
  "transcript_source": "captions-manual",
  "asr_model": null,
  "lenses": {
    "summary": {"tldr": "…", "key_points": ["…"], "audience": null},
    "moments": [{"t": 65, "title": "Key moment", "note": "Why it matters."}],
    "claims": [{
      "id": "c1", "claim_reviewed": "≤75 chars", "quote": "…", "t": 312, "kind": "fact",
      "verdict": "mostly-true", "rating": 4, "confidence": "medium", "rationale": "…",
      "evidence": [{"url": "https://…", "publisher": "…", "published": null, "retrieved": "2026-11-15", "snippet": "≤25 words"}]
    }]
  },
  "caveats": []
}
```

Optional `"report_language": "tr"` or `"report_language": "en"` selects all report interface labels (also supported in `compare.json`). Without it, the renderer uses `transcript.json` language when it is `tr` or `en`, otherwise English; comparison uses the first available transcript. Analysis prose is preserved.

Known lenses (`summary`, `moments`, `claims`, `mentions`, `actions`, `steps`, `hook`, `sources`, `tone`) get dedicated sections; any other lens renders generically, so a new lens needs no code change. Claims follow Google's [ClaimReview](https://developers.google.com/search/docs/appearance/structured-data/factcheck) shape. Metadata from `meta.json` always wins over the agent's copy.

`report.html` is a single file: inline CSS/JS, no external requests (CSP `default-src 'none'`), light/dark, mobile-first at 390 px, sticky table of contents, a proportional verdict bar and five-dot truth meters, claim search and filters, copy-as-Markdown, print layout. The full transcript starts collapsed and can be searched. Frame images are embedded in the HTML as JPEG data URLs, in a lazy-loaded horizontal gallery. All text is escaped and links are restricted to http(s). Timestamps deep-link on YouTube; other platforms show plain times.

</details>

## Claude skill

[`skills/video-analysis`](skills/video-analysis) is the agent side: modes (direct answer, report, compare), error handling, lens selection, claim research rules, and [`evals/`](skills/video-analysis/evals) in the `claude plugin eval` layout. Install by copying or symlinking the folder into `~/.claude/skills/video-analysis` (and `~/.codex/skills/` for Codex). Add a lens by adding one `lenses/<name>.md` file.

The copy in this repo is synced from the maintainer's skills folder with `scripts/sync-skill.sh`.

## Tests

```bash
python3.11 -m venv .venv && source .venv/bin/activate    # or any newer Python
pip install -e '.[dev]' ruff
ruff check .
pytest -q
```

All tests run offline. yt-dlp and mlx-whisper are mocked; one frame test also runs the real `ffmpeg` on a generated clip and is skipped when `ffmpeg` is missing. CI runs the same checks on Python 3.11 and 3.12.

## Legacy command: `yt-captions-md`

<details>
<summary>The older captions-only command</summary>

The original YouTube-captions-to-Markdown CLI still ships unchanged:

```bash
yt-captions-md --lang tr,en --timestamps --out ~/yt-transcripts "https://www.youtube.com/watch?v=VIDEO_ID"
yt-captions-md --file urls.txt
```

Flags: `--lang`, `--timestamps`, `--out` (default `./output` or `YT_CAPTIONS_OUT`), `--file/-f`. Output: `OK URL -> path` / `FAIL URL: reason`, exit 1 on any failure. [`examples/sample-transcript.md`](examples/sample-transcript.md) shows the file format, made from caption lines written for this repository.

</details>

## Project layout

<details>
<summary>Folder tree</summary>

```
video_intel/          fetch, ASR, frames, window, doctor, report, compare, validation
video_intel/schema/   analysis + compare JSON schemas
youtube_transcript/   legacy CLI and shared caption helpers
skills/video-analysis/  Claude skill (SKILL.md, lenses/, evals/)
docs/                 design spec
examples/             sample output from made-up captions
tests/                offline test suite
```

</details>

## Note on use

Platform terms restrict downloading and redistribution. Keep outputs private, quote briefly, and do not republish media. Cookies are never read unless you pass `--cookies-from-browser`.

## License

[MIT](LICENSE)
