"""User-facing descriptions (shown next to controls) and the in-app Help page."""
from __future__ import annotations

from . import config
from .style import ENTRANCES, EXITS, KARAOKE_MODES, LINE_EFFECTS, VIDEO_QUALITIES, WORD_EFFECTS

WORD_EFFECT_HELP = {
    "None": "Plain lines, no per-word animation.",
    "Karaoke": "Words fill with the highlight colour as they are spoken.",
    "Highlight Color": "The spoken word switches to the highlight colour.",
    "Spotlight": "Every word is dimmed except the one being spoken.",
    "Glow Word": "The spoken word gets a glowing outline in the highlight colour.",
    "Pop": "The spoken word grows, then settles back.",
    "Bounce": "The spoken word squashes and stretches.",
    "Slam": "Words appear one by one, landing from big to normal size.",
    "Box Highlight": "A coloured box sits behind the spoken word.",
    "Shake": "The spoken word wiggles.",
    "Rotate": "The spoken word tilts (2D or 3D).",
    "Flip Words": "Words flip up into view one by one.",
    "Reveal": "Words appear one by one, instantly.",
    "Fade-in Words": "Words fade in one by one.",
    "Blur-in Words": "Words come into focus one by one.",
    "Typewriter": "Letters appear one at a time.",
}

ENTRANCE_HELP = {
    "None": "The line simply appears.",
    "Slide Up": "Rises a little into place.",
    "Slide Down": "Drops a little into place.",
    "Slide from Left": "Slides in from the left.",
    "Slide from Right": "Slides in from the right.",
    "Pop In": "Grows from small with a slight overshoot.",
    "Zoom Down": "Starts large and shrinks into place.",
    "Unfold": "Opens vertically from a flat line.",
    "Flip In": "Flips forward in 3D.",
    "Swing In": "Swings into place like a hanging sign.",
    "Blur In": "Comes into focus.",
    "Wipe In": "Revealed from left to right.",
    "Wipe Down": "Revealed from top to bottom.",
    "Wipe from Center": "Revealed outwards from the middle.",
    "Tracking In": "Letters start spread out and close up.",
}

EXIT_HELP = {
    "None": "The line simply disappears.",
    "Shrink Out": "Shrinks to nothing.",
    "Zoom Out": "Grows and dissolves.",
    "Fold Out": "Squashes flat vertically.",
    "Flip Out": "Flips away in 3D.",
    "Blur Out": "Goes out of focus.",
    "Wipe Out": "Wiped away left to right.",
}

EXTRA_HELP = {
    "Fade": "Fades each line in and out (set the duration).",
    "Soft Edges": "Slightly softens the text edges.",
    "Glow": "Adds a coloured blurred glow behind the text.",
}

KARAOKE_HELP = {
    "Smooth Fill": "colour sweeps across each word over its duration",
    "Instant": "each word changes colour the moment it starts",
    "Outline Sweep": "the outline sweeps across instead of the fill",
}

assert set(WORD_EFFECT_HELP) == set(WORD_EFFECTS)
assert set(ENTRANCE_HELP) == set(ENTRANCES) and set(EXIT_HELP) == set(EXITS)
assert set(EXTRA_HELP) == set(LINE_EFFECTS) and set(KARAOKE_HELP) == set(KARAOKE_MODES)


def _table(rows: dict[str, str], head=("Option", "What it does")) -> str:
    lines = [f"| {head[0]} | {head[1]} |", "|---|---|"]
    lines += [f"| **{k}** | {v} |" for k, v in rows.items()]
    return "\n".join(lines)


def help_markdown() -> str:
    qualities = ", ".join(f"**{k}**" for k in VIDEO_QUALITIES)
    return f"""
# {config.APP_NAME} help

{config.APP_NAME} turns speech in a video into styled, animated subtitles and burns them into the video.
You also get `.srt`, `.vtt` and `.ass` subtitle files.

## Quick start

1. **Upload** a video in step 1 and press **Transcribe**.
2. **Read through the transcript** in step 2 and fix any mistakes.
3. **Click a preset** in step 3, then adjust the font, colours, position and animations. Check the live preview.
4. Press **Render subtitled video** in step 4 and download the results.

---

## 1 · Upload & transcribe

- **Spoken language**: pick *English* or *Hindi* if you know it. *Auto-detect* works well, but it can
  guess wrong on short clips or mixed speech.
- **Whisper model**: bigger models are more accurate and slower.

  | Model | When to use |
  |---|---|
  | **turbo** (default) | Best balance of speed and accuracy. Recommended. |
  | **tiny / base / small** | Quick drafts, or slow computers. Expect more mistakes. |
  | **medium / large-v3** | When turbo makes mistakes. large-v3 is the most accurate and the slowest. |

  The first use of a model downloads it, which can take a few minutes.
- **Translate speech to English**: creates English subtitles from Hindi (or other) speech. This uses the
  `{config.TRANSLATION_MODEL}` model, because turbo cannot translate, so it is slower.
- A long video can take a few minutes to transcribe. The progress bar shows how far along it is.

## 2 · Review transcript

- Each line in the box is one chunk of speech. **Edit freely**: fix spellings, add or delete words, join
  or split lines.
- Timings re-align automatically. Words you leave alone keep their exact timing, and new or changed
  words share the time of the words around them.
- Changes show in the preview once you click outside the text box.
- **Subtitle script**
  - *As transcribed*: show the text exactly as in the box.
  - *Roman (Hinglish)*: converts Devanagari to Roman letters (नमस्ते → namaste).
  - *Devanagari*: converts Roman/English words to Devanagari.
  - Conversion uses the ai4bharat models. The first use downloads them (about 120 MB each).
  - Whisper sometimes writes English words in Devanagari, which can give odd Hinglish spellings. Fix
    them in the transcript box.
- **UPPERCASE subtitles**: capitalises Roman text. Devanagari has no case, so it is unaffected.

## 3 · Style & preview

### Presets
Click a preset to apply it instantly. Your **subtitle script** and **video quality** are kept. If the
preset's font can't show your script (for example a Latin-only font with Hindi text), a Devanagari font
is used instead.

**Animated preset preview**: with *Show an animated preview of the selected preset* ticked, picking a preset
plays a short looping clip of it on sample text, so you can compare presets before uploading anything. The sample
is in Hindi when your subtitles are in Devanagari (or, before transcribing, for the Hindi presets). Untick it to
hide the clip. The preview on the right still shows your own video with your current tweaks.

To keep your own look, type a name under **Save current style as** and press **Save preset**. Your presets
are marked with ★ and can be deleted. Built-in presets can't be deleted. **Re-apply selected preset**
resets your tweaks to the preset.

**Moving presets to another computer** (under *Share & manage custom presets*):
- **Export selected ★ preset** or **Export all custom presets** creates a `.json` file to download.
- On the other machine or SubForge instance, press **Import presets (.json)** and pick that file.
  - A preset with the same name and settings is skipped. One with the same name but different settings is
    added as "*Name (imported)*", so nothing is overwritten.
  - Anything the other instance can't use, such as a font it doesn't have, is replaced with a default, and
    you are told what changed.
- **Erase all custom presets** deletes every ★ preset after asking you to confirm. Built-in presets stay.
  Export first if you might want them back.

### Font
- Only fonts that can display your subtitle script are listed. Click a sample image to choose it.
- **Size** and all distances are measured on a 1080-pixel-tall frame. A style looks the same on a
  vertical short and on a 4K landscape video.
- **Faux bold** thickens fonts that have no bold version. **Letter spacing** can be negative to tighten text.

### Colors
- **Text**: the main text colour.
- **Highlight**: used by word effects (the karaoke fill, the spoken-word colour, Glow Word).
- **Outline / box**: the outline colour, or the box colour when *Border style* is *Box behind line*.
- **Shadow**: the drop-shadow colour.
- Opacity sliders go from 100% (solid) to 0% (invisible). A semi-transparent box (around 60–70%) is a
  good, readable "news" look.

### Layout
- **Position on screen**: nine positions. Choose a top position if the video already has text at the
  bottom (burned-in captions, lower thirds).
- **Side margin / Top/bottom margin**: distance from the frame edges.
- **Max words per line / Max characters per line**: short lines (2–4 words) suit vertical shorts; longer
  lines (7–10 words) suit landscape videos. A new line also starts after a pause or at the end of a sentence.

### Line animation
How each subtitle line enters and leaves. Pick one **entrance** and one **exit**. The duration slider
controls both, and an animation never takes more than half of a line's time on screen.

{_table(ENTRANCE_HELP, ("Entrance", "Effect"))}

{_table(EXIT_HELP, ("Exit", "Effect"))}

**Extras** can be combined with anything:

{_table(EXTRA_HELP, ("Extra", "Effect"))}

### Word effects
Animate each word as it is spoken. Choose one.

{_table(WORD_EFFECT_HELP, ("Word effect", "Effect"))}

Extra settings appear under some effects:
- **Karaoke style**: {"; ".join(f"*{k}*: {v}" for k, v in KARAOKE_HELP.items())}.
- **Also use the highlight color on the active word**: for Pop, Bounce, Slam, Box Highlight, Shake,
  Rotate, Flip Words and Spotlight.
- **Pop size**, **Box color / padding**, **Tilt / Rotate**, **Shake strength**, **Inactive word opacity**
  (Spotlight).

### Live preview
- The preview image updates automatically when you change a setting.
- Move **Preview at (seconds)** to check another moment, for example a long line or a Hindi word.
- **The image is a still frame, so animations don't show in it.** Press **▶ Play 4s clip** to watch a
  short animated preview.

## 4 · Render

- **Video quality**: {qualities}. *High* is right for most uses. *Best* is slower to encode and gives
  larger files; *Small file* is quicker to upload but less sharp.
- The audio is copied unchanged when possible.
- **Downloads**
  - `_subtitled.mp4`: the video with the subtitles burned in.
  - `.srt`: plain subtitles for YouTube, video players and editors.
  - `.vtt`: plain subtitles for web players.
  - `.ass`: the fully styled subtitles, with every animation, for Aegisub or players such as VLC and mpv.

---

## Troubleshooting

| Problem | What to try |
|---|---|
| Words are wrong or missing | Correct them in the transcript box, or transcribe again with *medium* or *large-v3*. Setting the spoken language also helps. |
| Hindi shows as boxes or broken letters | Choose a font from the list shown for your script; *Mukta* and *Hind* are safe choices. |
| Hinglish spellings look odd | The conversion spells words by sound. Fix them in the transcript, or use *Devanagari*. |
| Subtitles overlap text already in the video | Choose a top position, or increase *Top/bottom margin*. |
| Lines are too long or cover the face | Lower *Max words per line* or *Size*. |
| I can't see my animation | Press **▶ Play 4s clip**; the preview image is a still. |
| The preview didn't update after editing text | Click outside the transcript box, or press **↻ Refresh frame**. |
| Render button is greyed out | Transcribe the video first. |
| "No speech was detected" | The video may be music only or very quiet. Try another model or set the language. |

## Good to know

- Uploads and results are kept on this computer for {config.JOB_MAX_AGE_HOURS} hours, then deleted
  automatically. Download what you need.
- Nothing is sent to an online service. Whisper and the transliteration models run locally.
"""
