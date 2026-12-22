# FeverFilm — local, first-party video production

FeverKit's original marketing skills cover factual documentary planning and deterministic code-rendered explainers. The optional first-party Python CLI renders four original motion-card types (title, metric, comparison, process) with an installed FFmpeg. It does not copy an upstream template library or provide a full 3D compositor, TTS engine or automatic video posting.

## Install the skills

From a FeverKit checkout:

```sh
python3 tools/feverkit.py plan --project /path/to/video-project --profile marketing
```

Review the plan; use the usual `apply --yes` workflow if approved. OpenCode's native engine also installs the two Markdown skills and copies the first-party renderer, example and local recipe into `.feverkit/feverfilm/`. Cursor/Codex can read the portable `.agents/skills/` copies or the checkout. The CLI is run explicitly from the FeverKit checkout (or OpenCode's copied `.feverkit/feverfilm/` directory); project Markdown installation never executes it.

## Render a locally generated storyboard

Requirements: Python 3, an installed FFmpeg build with drawtext/libfreetype and libx264, and an authorized local TTF/OTF font. The tool does not install software, download fonts or contact any API. Output needs an existing writable directory. Example (replace the font path):

```sh
python3 tools/feverfilm.py validate examples/feverfilm-storyboard.json
python3 tools/feverfilm.py render examples/feverfilm-storyboard.json --output demo.mp4 --font /path/to/font.ttf
ffprobe -v error -show_streams -show_format demo.mp4
```

Use `--audio narration.wav` to include an existing authorized narration/music mix. Audio is padded or trimmed to the storyboard duration; without it, MP4 is silent. Captions are exported as an SRT sidecar, with one caption per scene; caption timing is scene-level, not speech alignment. No synthetic voice is generated. The renderer avoids overwriting output files, runs locally, and uses fixed timing and basic text fade-in. Review line wrapping against your font and inspect every scene. Comparison bars use supplied nonnegative values on the same baseline; units must be consistent. Edit the JSON to change scene content.

## Example agent request

> Use FeverFilm's documentary-director and video-explainer skills. Research my subject, build an evidence ledger and original storyboard, validate it with the FeverFilm CLI, and render a draft using local FFmpeg. Show the video, captions, and QA evidence. Use actual source data and an approved font/audio track only. No paid API or publishing. For advanced 3D, propose an approved renderer separately.

## Upstream provenance and boundaries

- [Explainer Video](https://github.com/doorlessai/explainer-video) is an optional separate engine, not FeverFilm. The [upstream MIT license](https://github.com/doorlessai/explainer-video/blob/main/LICENSE), copyright 2026 Crazy Mei, was confirmed on 2026-12-22. Review its dependencies, asset rights, resource usage and current installation instructions before any execution. No upstream source or template is bundled. Use the catalog's `explainer-video` ID for an explicitly approved source-only download; retain upstream notices if redistributing authorized materials.
- [Proxima](https://vfxproxima.com/) offers individual free documentary skills through post-specific links. No redistribution permission was confirmed; FeverKit's documentary skill is original and uses only the high-level concept. If the user supplies a specific post or download, review its license and contents before integrating. Do not automatically follow accounts or circumvent the download workflow.
- No commercial-media rights are implied by any repository license. Independently review artwork, voices, fonts, data and music. Never use an identifiable creator's branding or falsely claim that upstream work belongs to FeverKit.
