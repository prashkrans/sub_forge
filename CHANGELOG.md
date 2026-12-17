# Changelog

## SubForge 1.0 (2026-12-17): rewrite of "auto subs advanced"

### Getting it running
- Python 3.10 virtualenv (`.venv`). ai4bharat → fairseq 0.12.2 does not work on 3.11+.
- Pinned `tensorflow==2.15.1` / `keras==2.15.0`. ai4bharat → urduhack → tf2crf → tensorflow-addons breaks on Keras 3.
- PyTorch ≥ 2.6 loads with `weights_only=True`; `argparse.Namespace` is allow-listed so the ai4bharat
  checkpoints load.
- Gradio 6 API updates: theme/css moved to `launch()`, `buttons=[]`, and so on.
- Whisper **turbo** is the default and runs on Apple Silicon (MPS). A DTW float64 call is patched, and it falls back to
  the CPU on error. MPS is about 1.7× faster than the CPU on an M4.
- Exact versions are pinned in `requirements.txt` and `requirements-dev.txt`.

### Architecture
- The single script became a package: `subtitler/` (config, models, transcribe, scripts, style, ass, exports,
  fonts, media, pipeline, preset_preview, help_text). `app.py` only contains the UI.
- Each upload gets its own job folder under `resources/jobs/`, which is safe with several users at once and auto-deleted after 48 h.
- ffmpeg runs inside the job folder with relative names, so odd filenames (spaces, quotes, emoji) are safe.
- Removed: the old numbered scripts, the Groq integration, Kruti Dev fonts and templates, unused JSON configs, zips
  and thumbnails, unused font folders, and the old VM/ngrok/nginx deployment scripts (replaced by Docker).

### Rendering
- **Unicode Devanagari replaces Kruti Dev.** The `ass` filter with `shaping=complex` shapes Hindi correctly;
  the old `subtitles` filter garbled it (दिखता → दखिता).
- **Exact font selection:** each render uses a copy of the chosen font under a private family name, so libass
  can't substitute a system font. `scripts/check_fonts.py` verifies every font.
- The canvas is always 1080 px tall, so a style looks the same on shorts, landscape video and 4K.
- `.srt`, `.vtt` and `.ass` downloads come alongside the MP4, with quality presets (Best / High / Balanced / Small file).

### Transcript
- The transcript is editable. Words you leave alone keep their timings, and edited, added or removed words are re-timed
  automatically.
- Subtitle script: as transcribed, Roman (Hinglish) or Devanagari (ai4bharat, lazy-loaded and cached). The
  Hinglish fixes dictionary was cleaned up.
- Translation to English, which switches to the `medium` model because turbo can't translate.

### Styling
- **Fonts:** 45 bundled fonts, each with a preview, and the list only shows fonts that can display the current script.
  - 15 Devanagari fonts (Mukta, Hind, Poppins, Noto Sans Devanagari, Kalam, Yatra One, Rozha One, Khand,
    Rajdhani, Biryani, Martel, Laila, Sarpanch, Amita, Tiro Devanagari Hindi).
  - Popular caption fonts (Montserrat Black/ExtraBold, Inter, Bebas Neue, Anton, Permanent Marker, Press Start 2P,
    Pacifico, Teko, Baloo 2, Creepster, Lobster, VT323). Static weights were cut from variable fonts.
  - Every bundled font is under an open licence (SIL OFL or Apache 2.0) or freeware that allows redistribution,
    with its licence file included. `fonts.json` records each font's licence and whether it is bundled.
  - 18 fonts from the original project that are free to use but not licensed for redistribution are local-only:
    they are excluded from git and Docker, skipped when absent, and no built-in preset uses them.
- **Colours:** text, highlight, outline/box and shadow, each with its own opacity. Border style is outline + shadow, or
  a box behind the line.
- **Layout:** 3×3 position picker, margins, max words and max characters per line. Lines also break at pauses and at sentence ends.
- **Line animation:**
  - 14 entrances: slides ×4, Pop In, Zoom Down, Unfold, Flip In, Swing In, Blur In, Wipe In/Down/from Center,
    Tracking In.
  - 6 exits: Shrink, Zoom, Fold, Flip, Blur, Wipe.
  - Extras: Fade, Soft Edges, Glow.
- **Word effects (15):** Karaoke (3 styles), Highlight Color, Spotlight, Glow Word, Pop, Bounce, Slam, Box
  Highlight, Shake, Rotate, Flip Words, Reveal, Fade-in Words, Blur-in Words, Typewriter.
- Italic, faux bold, letter spacing, UPPERCASE.

### Presets
- **34 built-in presets** in three sets:
  - Originals: Classic, Shorts Pop, Karaoke, Boxed Highlight, Neon, Typewriter, News Box, Hindi Bold,
    Spotlight, Slam, Cinematic, Glow Words.
  - Combined styles: Podcast Clips, Viral Hook, Comic Book, Retro Arcade, Horror Night, Elegant Script, Lower
    Third, Hacker Terminal, Sunset Karaoke, Sticker Bubble, Desi Spotlight, Hindi Karaoke.
  - Popular creator styles: Bold Creator, Clean Creator, Story Box, Movie Trailer, Impact Slam, Marker Vlog,
    8-bit Gamer, Lifestyle Script, Hindi News, Hindi Reels.
- Built-in presets can't be deleted. Applying a preset keeps your subtitle script and video quality, and swaps in a Devanagari font when needed.
- Custom presets (★) can be saved and deleted, **exported/imported** as `.json` (safe merging, unusable values replaced and
  reported), and **erased all at once** after a confirmation.

### UI
- Name: **SubForge**.
- Four numbered step cards, a centred layout, and a sticky live preview that updates as you change settings. A "Play 4s clip" button shows a short animated preview.
- Custom theme:
  - selected choices are filled chips;
  - checkboxes and inputs have solid borders, and secondary buttons are outlined;
  - delete/erase buttons are red;
  - colour swatches are outlined so white and black stay visible;
  - works in light and dark mode.
- A one-line description is shown for the selected word effect, entrance and exit.
- **Help page** at `/help`, linked from the navbar and the header. It covers every step, all effects, and troubleshooting.

### Preset preview and Docker
- **Animated preset preview** in the Presets tab (optional checkbox): a looping 5-second clip of the selected preset
  on sample text, in Hindi or English to match your subtitles. Clips are cached, and built-in previews are
  pre-rendered in the background at startup.
- **Docker image** (`Dockerfile`, `docker-compose.yml`):
  - CPU build by default; NVIDIA via `--build-arg TORCH_INDEX=...cu126`. Runs as a non-root user.
  - `/models` volume for the Whisper and ai4bharat models, `/data` volume for jobs, presets, logs and caches
    (`SUBFORGE_DATA_DIR`).
  - Health check, plus an entrypoint that seeds ai4bharat's bundled language lists into the model volume (without
    it, transliteration fails for a non-root user).

### Publishing
- MIT `LICENSE` for the code; fonts keep their own licences (`resources/fonts/README.md`).
- `.gitignore` excludes runtime data, personal media and local-only fonts. Tests check that every bundled font ships
  with its licence and that every local-only font is ignored by git and Docker.
- README rewritten for GitHub; the Help page and the docs reflect the current feature set.

### Quality
- 501 pytest tests: 499 fast, plus 2 slow end-to-end tests that run Whisper tiny and ai4bharat.
- Every preset, effect combination and font is checked automatically. Effects were also checked by rendering real frames.
- The Docker image was tested end to end in a container: Whisper, both ai4bharat directions, and Devanagari and Roman renders.
