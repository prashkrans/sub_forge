# SubForge

**Auto-generate, style and burn subtitles into your videos.**

SubForge transcribes a video with [Whisper](https://github.com/openai/whisper), lets you correct the transcript,
styles the subtitles with animated [Advanced SubStation Alpha](http://www.tcax.org/docs/ass-specs.htm) effects
and burns them into the video with ffmpeg. You get the subtitled MP4 plus `.srt`, `.vtt` and `.ass` files. Hindi
is supported in Devanagari, or as Roman Hinglish via the [ai4bharat](https://github.com/AI4Bharat/IndicXlit)
transliteration models. Everything runs locally; nothing is sent to an online service.

## Features

- **Transcription**: Whisper `turbo` by default (tiny → large-v3 selectable), language auto-detect, optional
  translation to English. Runs on CUDA, Apple Silicon (MPS) or CPU.
- **Editable transcript**: fix, add or remove words. Unchanged words keep their timestamps and edits are re-timed
  automatically.
- **Hindi**: show subtitles as transcribed, in Roman (Hinglish) or in Devanagari, with correct complex-script shaping.
- **Styling**: 45 bundled fonts with previews (filtered to those that can display your script), colours and
  opacity, outline/shadow or box-behind-text, a 3×3 position picker, and line length limits.
- **Animation**:
  - 14 line entrances, 6 exits, and the extras Fade, Soft Edges and Glow;
  - 15 word effects timed to speech: karaoke, spotlight, glow word, pop, bounce, slam, box highlight, typewriter
    and more.
- **34 built-in presets**, each with an optional animated preview. Custom presets can be saved, exported and
  imported as `.json`, or erased all at once.
- **Live preview** of your own video that updates as you change settings, plus a 4-second animated clip.
- **Built-in help page** (`/help`) covering every option.

## Quick start

Requirements:
- Python **3.10** (ai4bharat → fairseq does not support 3.11+);
- an ffmpeg built with libass and HarfBuzz (`brew install ffmpeg` on macOS, `apt install ffmpeg` on Debian/Ubuntu).

```bash
git clone <repository-url> subforge && cd subforge
uv venv --python 3.10 .venv            # or: python3.10 -m venv .venv
uv pip install --python .venv/bin/python -r requirements.txt
.venv/bin/python app.py                # http://127.0.0.1:7861
```

`uv` is recommended: recent `pip` versions can reject the old dependency metadata of `fairseq` 0.12.2, which `uv`
installs cleanly.
The first transcription downloads the Whisper model, and the first Roman/Devanagari conversion downloads the
ai4bharat models (~120 MB each).

### Docker

```bash
docker compose up --build              # http://localhost:7861
# or
docker build -t subforge .
docker run -p 7861:7861 -v subforge-models:/models -v subforge-data:/data subforge
```

- **`/models`** caches the Whisper and ai4bharat models. Keep it as a volume so they download only once.
- **`/data`** holds jobs, custom presets, logs and preview caches.
- **CPU-only image.** Docker on a Mac can't use the Apple GPU, so transcription is slower than running natively.
- **NVIDIA GPU:** `docker build --build-arg TORCH_INDEX=https://download.pytorch.org/whl/cu126 -t subforge-gpu .`,
  then `docker run --gpus all ...`.
- **Building for a server from Apple Silicon:** `docker buildx build --platform linux/amd64 -t subforge .`

### Configuration

All environment variables are optional:

| Variable | Default | Purpose |
|---|---|---|
| `WHISPER_MODEL` | `turbo` | Default model in the UI |
| `WHISPER_TRANSLATION_MODEL` | `medium` | Used when "Translate to English" is ticked (turbo can't translate) |
| `WHISPER_DEVICE` | auto (`cuda` → `mps` → `cpu`) | Force a device |
| `PORT` | `7861` | Server port |
| `SUBFORGE_DATA_DIR` | `resources/` | Where jobs, custom presets, logs and caches are written |

## How it works

1. **Upload & transcribe**: pick the model and spoken language, or leave it on auto-detect.
2. **Review transcript**: one segment per line; edit freely. Choose the subtitle script.
3. **Style & preview**: apply a preset, then adjust the font, colours, layout and animations. The preview frame
   refreshes as you go, and **Play 4s clip** shows the animation.
4. **Render**: download the subtitled MP4 plus `.srt`, `.vtt` and `.ass`.

Each upload gets its own folder under `resources/jobs/`, deleted after 48 h, so concurrent users never share
files. Custom presets live in `resources/presets/user_presets.json`. The export format is `subforge-presets` v1.

### Effects

- **Line entrance** (pick one): Slide Up/Down/from Left/from Right, Pop In, Zoom Down, Unfold, Flip In, Swing In,
  Blur In, Wipe In, Wipe Down, Wipe from Center, Tracking In. It's a single choice because ASS allows only one
  `\move` and one `\clip` per line.
- **Line exit** (pick one): Shrink Out, Zoom Out, Fold Out, Flip Out, Blur Out, Wipe Out.
- **Extras** (combine freely): Fade, Soft Edges, Glow.
- **Word effects** (one at a time): Karaoke (smooth fill / instant / outline sweep), Highlight Color, Spotlight,
  Glow Word, Pop, Bounce, Slam, Box Highlight, Shake, Rotate, Flip Words, Reveal, Fade-in Words, Blur-in Words,
  Typewriter.

## Project layout

```
app.py                    Gradio UI (layout + event wiring only)
subtitler/
  config.py               paths and settings
  models.py               Word / transcript model, edit re-alignment
  transcribe.py           Whisper (model cache, MPS support)
  scripts.py              Roman <-> Devanagari conversion (ai4bharat, lazy-loaded)
  style.py                StyleOptions, choices, presets, preset import/export
  ass.py                  line grouping + ASS document/effects generation
  exports.py              .srt / .vtt
  fonts.py                font registry, previews, render-time font isolation
  media.py                ffprobe / ffmpeg (burn, preview frame & clip)
  pipeline.py             jobs and the high-level operations the UI calls
  preset_preview.py       cached demo clips for the preset preview
  help_text.py            effect descriptions and the in-app Help page
fonts.json                font registry (label, file, licence, bundled)
resources/fonts/          bundled fonts, each with its licence (see resources/fonts/README.md)
scripts/check_fonts.py    verifies libass renders every font from our files
tests/                    pytest suite
Dockerfile, docker-compose.yml, docker/entrypoint.sh
```

## Development

```bash
uv pip install --python .venv/bin/python -r requirements-dev.txt
.venv/bin/python -m pytest            # fast suite (~10 s, needs ffmpeg)
.venv/bin/python -m pytest -m slow    # also runs Whisper tiny + ai4bharat end to end (downloads models)
.venv/bin/python -m scripts.check_fonts
```

## Fonts and licensing

- **Code:** SubForge's own code is released under the [MIT License](LICENSE).
- **Bundled fonts** keep their own licences (SIL OFL 1.1, Apache 2.0, or a freeware licence that allows
  redistribution). The licence file sits next to each font, and the full list is in
  [resources/fonts/README.md](resources/fonts/README.md).
- **Adding a font:**
  1. put it in a folder under `resources/fonts/` together with its licence;
  2. add `{"label", "file", "license", "bundled": true}` to `fonts.json`.

  Previews are generated on the next start.
- **Fonts you may use but not redistribute:** add them with `"bundled": false` and add their folder to
  `.gitignore` and `.dockerignore`. They work locally, are skipped where absent, and a test fails if one isn't
  ignored.

## Rendering notes

- **Use the `ass` filter with `shaping=complex`.** The `subtitles` filter falls back to simple shaping in common
  ffmpeg builds and garbles Indic scripts (दिखता → दखिता).
- **libass font matching is by family name and prefers system fonts.** macOS ships its own *Mukta* (Regular), so a
  bundled Mukta ExtraBold was silently ignored. Each render therefore uses a copy of the chosen font renamed to a
  private family (`SubFont <slug>`), alone in its own `fontsdir`.
- **Variable fonts:** libass doesn't reliably select a weight from a variable font, so Montserrat, Inter, Teko and
  Baloo 2 ship as static weights cut with `fontTools.varLib.instancer`.
- **Canvas:** every script uses `PlayResY: 1080` with the width following the aspect ratio, so sizes and margins look
  the same on a 720×1280 short and a 4K video. `ScaledBorderAndShadow: yes` keeps outlines proportional.
- **Whisper on Apple Silicon:** `whisper.timing.dtw` calls `.double()` on an MPS tensor, which MPS doesn't support.
  It is patched to move to the CPU first. MPS is ~1.7× faster than the CPU for turbo on an M4.
- **ai4bharat on modern PyTorch:** `torch.load` defaults to `weights_only=True` since 2.6. The checkpoints pickle
  `argparse.Namespace`, which is allow-listed. In Docker, the language lists ai4bharat ships are seeded into the
  model volume, because a non-root user can't write to the package folder.

### ASS quick reference

- Colours are `&HAABBGGRR` (alpha first, then **B**GR). `AA`: `00` opaque … `FF` invisible.
- `\1c \2c \3c \4c` = primary, secondary (karaoke "unsung"), outline/box, shadow colours; `\1a … \4a` = alphas.
- BorderStyle `1` = outline + shadow, `3` = opaque box drawn in the *outline* colour.
- `\t(t1,t2,[accel,]tags)` animates tags; times are relative to the line start. `\r` resets to the style, used
  between animated words so one word's transforms don't leak into the next.
- `\blur` only blurs the outline when `\bord` > 0, so blur effects drop the outline to 0 while blurred.
- Exit animations are written after each word's own tags so they override word transforms.

## License

[MIT](LICENSE) © 2026 Prashant Kumar. Fonts are licensed separately (see above).
