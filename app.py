"""Gradio UI. Run with:  .venv/bin/python app.py"""
from __future__ import annotations

import json
import logging
import re
import time
import uuid
from pathlib import Path

import gradio as gr

from subtitler import config, fonts, pipeline, preset_preview, scripts
from subtitler.models import transcript_to_text
from subtitler.style import (
    ALIGNMENTS, BORDER_STYLES, BUILTIN_PRESETS, COLORABLE_WORD_EFFECTS, ENTRANCES, EXITS, KARAOKE_MODES,
    LINE_EFFECTS, OUTPUT_SCRIPTS, VIDEO_QUALITIES, WORD_EFFECTS, StyleOptions, delete_user_preset,
    export_user_presets, get_preset, import_user_presets, list_presets, reset_user_presets, save_user_preset,
)
from subtitler.help_text import ENTRANCE_HELP, EXIT_HELP, WORD_EFFECT_HELP, help_markdown
from subtitler.transcribe import LANGUAGES, resolve_model, transcribe

log = logging.getLogger("app")
DEFAULT_DEVANAGARI_FONT = "Mukta"
# Preset application keeps these as the user set them
PRESET_EXCLUDED_KEYS = {"output_script", "video_quality"}

THEME = gr.themes.Soft(
    primary_hue="indigo", secondary_hue="violet", neutral_hue="slate",
    font=[gr.themes.Font(f) for f in ("Inter", "ui-sans-serif", "system-ui", "sans-serif")],
).set(
    # Choices (radio / checkbox chips): obvious borders and a filled selected state
    checkbox_label_background_fill="*neutral_50",
    checkbox_label_background_fill_dark="*neutral_800",
    checkbox_label_background_fill_hover="*primary_50",
    checkbox_label_background_fill_hover_dark="*neutral_700",
    checkbox_label_background_fill_selected="*primary_600",
    checkbox_label_background_fill_selected_dark="*primary_500",
    checkbox_label_text_color_selected="white",
    checkbox_label_text_color_selected_dark="white",
    checkbox_label_border_color="*neutral_300",
    checkbox_label_border_color_dark="*neutral_600",
    checkbox_label_border_color_hover="*primary_400",
    checkbox_label_border_color_selected="*primary_700",
    checkbox_label_border_color_selected_dark="*primary_300",
    checkbox_label_border_width="1.5px",
    checkbox_label_border_width_dark="1.5px",
    checkbox_label_text_weight="500",
    checkbox_border_width="2px",
    checkbox_border_color="*neutral_400",
    checkbox_border_color_dark="*neutral_400",
    checkbox_border_color_selected="white",
    checkbox_background_color_selected="*primary_600",
    checkbox_background_color_selected_dark="*primary_400",
    # Inputs and blocks
    input_border_width="1.5px",
    input_border_color="*neutral_300",
    input_border_color_dark="*neutral_600",
    block_title_text_weight="600",
    block_label_text_weight="600",
    # Buttons: secondary buttons look like buttons, not text
    button_secondary_background_fill="white",
    button_secondary_background_fill_dark="*neutral_800",
    button_secondary_background_fill_hover="*primary_50",
    button_secondary_background_fill_hover_dark="*neutral_700",
    button_secondary_border_color="*primary_300",
    button_secondary_border_color_dark="*primary_400",
    button_secondary_text_color="*primary_700",
    button_secondary_text_color_dark="*primary_200",
    button_primary_shadow="0 2px 6px rgba(79, 70, 229, .35)",
)

CSS = """
footer { display: none !important; }
.gradio-container { max-width: 1440px !important; margin-left: auto !important; margin-right: auto !important; }
#app-header a { color: white !important; font-weight: 600; text-decoration: underline; }
#help-page { max-width: 980px; margin: 0 auto; }
#help-page table { width: 100%; }

/* Header */
#app-header { padding: 18px 22px; border-radius: 16px; margin-bottom: 4px;
  background: linear-gradient(120deg, var(--primary-600), var(--secondary-500)); }
#app-header h1, #app-header p { color: white !important; margin: 0; }
#app-header h1 { font-size: 1.9rem; }
#app-header p { opacity: .92; margin-top: 4px; }

/* Step cards */
.step-card { border: 1.5px solid var(--border-color-primary); border-radius: 16px !important;
  padding: 14px 16px !important; background: var(--background-fill-secondary);
  box-shadow: 0 1px 3px rgba(15, 23, 42, .06); }
.step-head h3 { margin: 0 0 2px 0 !important; font-size: 1.15rem; display: flex; align-items: center; gap: 10px; }
.step-head .num { display: inline-flex; width: 28px; height: 28px; border-radius: 50%; align-items: center;
  justify-content: center; background: var(--primary-600); color: white; font-size: .95rem; flex: none; }
.step-head p { margin: 0 0 6px 38px !important; color: var(--body-text-color-subdued); font-size: .9rem; }

/* Status callouts */
.status { border-left: 4px solid var(--primary-500); background: var(--primary-50);
  padding: 8px 12px !important; border-radius: 8px; }
.dark .status { background: rgba(99, 102, 241, .14); }
.status p { margin: 0 !important; }
.status .status, .status .prose { border: 0 !important; background: transparent !important; padding: 0 !important; }
#save-row { align-items: flex-end; }
button.stop { background: var(--background-fill-primary) !important; color: #dc2626 !important;
  border: 1.5px solid #fca5a5 !important; }
button.stop:hover { background: #fef2f2 !important; }
.dark button.stop { color: #f87171 !important; border-color: #991b1b !important; }
.dark button.stop:hover { background: rgba(220, 38, 38, .15) !important; }
.preset-share { margin-top: 10px; padding: 10px !important; border: 1.5px dashed var(--border-color-primary) !important;
  border-radius: 12px !important; }
#save-row button { max-height: 44px; margin-bottom: 4px; }

/* Tabs: bigger, clearly selected */
button[role="tab"] { font-weight: 600 !important; font-size: .95rem !important; padding: 8px 14px !important; }
button[role="tab"][aria-selected="true"] { color: var(--primary-600) !important;
  border-bottom: 3px solid var(--primary-600) !important; background: var(--primary-50) !important;
  border-radius: 8px 8px 0 0; }
.dark button[role="tab"][aria-selected="true"] { color: var(--primary-300) !important;
  background: rgba(99, 102, 241, .14) !important; }

/* Bigger checkboxes / radio dots */
input[type="checkbox"], input[type="radio"] { width: 18px !important; height: 18px !important; }

/* Sticky live preview */
#preview-col { position: sticky; top: 12px; align-self: flex-start; }
#preview-img img { object-fit: contain; }

/* 3x3 position picker */
#align-grid .wrap { display: grid !important; grid-template-columns: repeat(3, 1fr); gap: 6px; max-width: 460px; }
#align-grid label { justify-content: center; }

/* Colour swatches: a ring that shows on light and dark pages, so white/black swatches never vanish */
.dialog-button { width: 52px !important; height: 30px !important; border-radius: 8px !important;
  border: 2px solid var(--neutral-400) !important; box-shadow: inset 0 0 0 2px rgba(255, 255, 255, .9),
  0 1px 2px rgba(15, 23, 42, .15) !important; cursor: pointer; }
.dialog-button:hover { border-color: var(--primary-500) !important; }
.dark .dialog-button { border-color: var(--neutral-400) !important;
  box-shadow: inset 0 0 0 2px rgba(15, 23, 42, .9) !important; }

.effect-help { color: var(--body-text-color-subdued); font-size: .9rem; }
.effect-help p { margin: 2px 0 !important; }
#transcribe-btn, #render-btn { font-size: 1.05rem; min-height: 46px; }
"""


def _step(num: int, title: str, hint: str) -> gr.Markdown:
    return gr.Markdown(f'### <span class="num">{num}</span> {title}\n{hint}', elem_classes="step-head")


# ---------------------------------------------------------------- helpers

def _style_from(values) -> StyleOptions:
    return StyleOptions.from_dict(dict(zip(StyleOptions.keys(), values)))


def _has_transcript(job) -> bool:
    return bool(job and job.get("segments"))


def _font_choices(job, transcript: str, output_script: str) -> list[fonts.FontInfo]:
    transcript = transcript or ""
    needs_dev = pipeline.needs_devanagari(job or {}, transcript, output_script)
    if output_script == "Devanagari":
        needs_latin = False  # Latin words get converted
    elif output_script == "Roman (Hinglish)":
        needs_latin = True
    else:
        needs_latin = not needs_dev or bool(scripts.LATIN_RE.search(transcript))
    return fonts.fonts_for(needs_devanagari=needs_dev, needs_latin=needs_latin)


def _gallery_items(choices: list[fonts.FontInfo]):
    return [(str(fonts.preview_path(f)), f.label) for f in choices]


def font_updates(job, transcript, output_script, current_font):
    choices = _font_choices(job, transcript, output_script)
    labels = [f.label for f in choices]
    value = current_font if current_font in labels else (
        DEFAULT_DEVANAGARI_FONT if DEFAULT_DEVANAGARI_FONT in labels else labels[0])
    return gr.update(choices=labels, value=value), gr.update(value=_gallery_items(choices)), labels


# ---------------------------------------------------------------- event handlers

def on_video_change(video):
    if not video:
        return None, "", "Upload a video to begin.", gr.update(interactive=False), None
    return (None, "", "Video loaded. Choose the spoken language (or leave auto-detect) and click **Transcribe**.",
            gr.update(interactive=False), None)


def do_transcribe(video, model, language, translate, output_script, current_font,
                  progress=gr.Progress(track_tqdm=True)):
    if not video:
        raise gr.Error("Please upload a video first.")
    started = time.time()
    progress(0, desc="Reading video")
    job = pipeline.new_job(video)
    if not job["has_audio"]:
        raise gr.Error("This video has no audio track to transcribe.")
    progress(0.02, desc=f"Transcribing with Whisper '{model}' (first run downloads the model)")
    segments, detected = transcribe(video, model, language, translate)
    job = pipeline.set_segments(job, segments, detected)
    text = transcript_to_text(segments)
    n_words = sum(len(s) for s in segments)
    used_model = resolve_model(model, translate)
    status = (f"✅ Transcribed **{n_words} words** (language: `{detected or language}`, model: `{used_model}`) "
              f"in {time.time() - started:.0f}s. Edit the transcript if needed, then style and preview below.")
    if not segments:
        status = "⚠️ No speech was detected in this video."
    font_dd, gallery, labels = font_updates(job, text, output_script, current_font)
    slider = gr.update(maximum=max(round(job["duration"], 1), 0.1), value=pipeline.default_preview_time(job),
                       interactive=True)
    ready = "Ready: press **Render** when the preview looks right." if segments else "Nothing to render."
    return job, text, status, slider, font_dd, gallery, labels, gr.update(interactive=bool(segments)), ready


def do_preview(job, transcript, at, *style_values):
    if not _has_transcript(job):
        return gr.skip()
    style = _style_from(style_values)
    try:
        return pipeline.render_preview_frame(job, transcript, style, float(at or 0))
    except Exception as e:  # keep the UI responsive; surface the error as a toast
        log.exception("Preview failed")
        gr.Warning(f"Preview failed: {e}")
        return gr.skip()


def do_preview_clip(job, transcript, at, *style_values):
    if not _has_transcript(job):
        raise gr.Error("Transcribe a video first.")
    style = _style_from(style_values)
    return gr.update(value=pipeline.render_preview_clip(job, transcript, style, float(at or 0)), visible=True)


def do_render(job, transcript, *style_values, progress=gr.Progress()):
    if not _has_transcript(job):
        raise gr.Error("Transcribe a video first.")
    style = _style_from(style_values)
    started = time.time()
    progress(0, desc="Preparing subtitles")
    paths = pipeline.render_final(
        job, transcript, style,
        progress=lambda it, **kw: progress.tqdm(it, **kw),
        on_progress=lambda frac: progress(frac, desc="Burning subtitles into video"),
    )
    status = f"✅ Rendered in {time.time() - started:.0f}s. Download the files below the video."
    return paths["video"], [paths["video"], paths["srt"], paths["vtt"], paths["ass"]], status


def on_word_effect(effect):
    return (
        gr.update(value=WORD_EFFECT_HELP.get(effect, "")),
        gr.update(visible=effect == "Karaoke"),
        gr.update(visible=effect in COLORABLE_WORD_EFFECTS),
        gr.update(visible=effect == "Pop"),
        gr.update(visible=effect == "Box Highlight"),
        gr.update(visible=effect == "Rotate"),
        gr.update(visible=effect == "Shake"),
        gr.update(visible=effect == "Spotlight"),
    )


def on_line_effects(effects):
    return gr.update(visible="Fade" in effects), gr.update(visible="Glow" in effects)


def anim_help(entrance, exit_) -> str:
    return f"**Entrance:** {ENTRANCE_HELP.get(entrance, '')}  \n**Exit:** {EXIT_HELP.get(exit_, '')}"


def on_entrance_exit(entrance, exit_):
    return gr.update(visible=entrance != "None" or exit_ != "None"), anim_help(entrance, exit_)


def apply_preset(name, job, transcript, *current_values):
    if not name:
        raise gr.Error("Pick a preset first.")
    current = dict(zip(StyleOptions.keys(), current_values))
    preset = get_preset(name).to_dict()
    for k in PRESET_EXCLUDED_KEYS:
        preset[k] = current[k]
    labels = [f.label for f in _font_choices(job, transcript, preset["output_script"])]
    if preset["font"] not in labels:
        fallback = DEFAULT_DEVANAGARI_FONT if DEFAULT_DEVANAGARI_FONT in labels else labels[0]
        gr.Info(f"'{preset['font']}' can't display this script, using '{fallback}' instead.")
        preset["font"] = fallback
    return [preset[k] for k in StyleOptions.keys()]


def do_save_preset(name, *style_values):
    try:
        label = save_user_preset(name, _style_from(style_values))
    except ValueError as e:
        raise gr.Error(str(e))
    gr.Info(f"Saved preset '{name.strip()}'.")
    return gr.update(choices=list_presets(), value=label)


def do_delete_preset(name):
    try:
        delete_user_preset(name or "")
    except ValueError as e:
        raise gr.Error(str(e))
    gr.Info(f"Deleted preset '{name[2:]}'.")
    return gr.update(choices=list_presets(), value=list_presets()[0])


def do_preset_preview(enabled, name, job, transcript, output_script):
    if not enabled:
        return gr.update(value=None, visible=False)
    if not name:
        return gr.skip()
    try:
        style = get_preset(name)
    except KeyError:  # e.g. a custom preset that was just deleted
        return gr.skip()
    lang = preset_preview.language_for(name, job, transcript or "", output_script)
    try:
        path = preset_preview.render(style, lang)
    except Exception as e:
        log.exception("Preset preview failed")
        gr.Warning(f"Couldn't render the preset preview: {e}")
        return gr.skip()
    return gr.update(value=str(path), visible=True, label=f"Preview: {name}")


def _write_export(names, filename: str) -> str:
    try:
        doc = export_user_presets(names)
    except ValueError as e:
        raise gr.Error(str(e))
    out_dir = config.JOBS_DIR / f"export-{uuid.uuid4().hex[:8]}"  # removed with old jobs after 48 h
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / filename
    path.write_text(json.dumps(doc, indent=2, ensure_ascii=False), encoding="utf-8")
    n = len(doc["presets"])
    gr.Info(f"Exported {n} preset{'s' * (n != 1)}. Download the file below.")
    return gr.update(value=str(path), visible=True)


def do_export_selected(name):
    if not name or not name.startswith("★ "):
        raise gr.Error("Select one of your ★ custom presets first (built-in presets are available everywhere).")
    slug = re.sub(r"[^\w-]+", "-", name[2:], flags=re.ASCII).strip("-").lower() or "preset"
    return _write_export([name], f"subforge-preset-{slug}.json")


def do_export_all():
    return _write_export(None, "subforge-presets.json")


def do_import(file, current):
    if not file:
        return gr.skip()
    try:
        labels, notes = import_user_presets(Path(file).read_bytes())
    except ValueError as e:
        raise gr.Error(str(e))
    for note in notes:
        gr.Warning(note)
    if labels:
        gr.Info(f"Imported {len(labels)} preset{'s' * (len(labels) != 1)}: {', '.join(l[2:] for l in labels)}. "
                "Click one to apply it.")
    elif not notes:
        gr.Info("Nothing to import.")
    return gr.update(choices=list_presets(), value=current)


def do_reset_ask():
    n = len(list_presets()) - len(BUILTIN_PRESETS)
    if n == 0:
        gr.Info("There are no custom presets to erase.")
        return gr.update(visible=False), gr.skip()
    msg = (f"**Erase all {n} custom preset{'s' * (n != 1)}?** This can't be undone. "
           "Export them first if you want a copy. Built-in presets are not affected.")
    return gr.update(visible=True), msg


def do_reset_confirm(current):
    n = reset_user_presets()
    gr.Info(f"Erased {n} custom preset{'s' * (n != 1)}.")
    value = current if current in BUILTIN_PRESETS else "Classic"
    return gr.update(choices=list_presets(), value=value), gr.update(visible=False), gr.update(value=None,
                                                                                               visible=False)


def on_gallery_select(labels, evt: gr.SelectData):
    if labels and evt.index is not None and evt.index < len(labels):
        return labels[evt.index]
    return gr.skip()


# ---------------------------------------------------------------- layout

def build_ui() -> gr.Blocks:
    d = StyleOptions()
    all_fonts = list(fonts.load_fonts().values())
    with gr.Blocks(title=config.APP_NAME, analytics_enabled=False, fill_width=False) as demo:
        job_state = gr.State(None)
        font_labels_state = gr.State([f.label for f in all_fonts])
        gr.Navbar(main_page_name="Studio")
        gr.Markdown(f"# {config.APP_NAME}\n{config.APP_TAGLINE} · New here? Read the [help page](help).",
                    elem_id="app-header")

        # ---- Step 1 & 2: upload + transcript
        with gr.Row(equal_height=True):
            with gr.Column(scale=5, elem_classes="step-card"):
                _step(1, "Upload & transcribe", "Pick a video, then press Transcribe.")
                video_in = gr.Video(label="Video", sources=["upload"], height=300)
                lang_radio = gr.Radio(list(LANGUAGES), value="Auto-detect", label="Spoken language")
                with gr.Row(equal_height=True):
                    model_dd = gr.Dropdown(config.WHISPER_MODELS, value=config.WHISPER_MODEL, label="Whisper model",
                                           info="turbo = best speed/quality", scale=1)
                    translate_cb = gr.Checkbox(label="Translate speech to English", scale=1,
                                               info=f"Uses '{config.TRANSLATION_MODEL}' (turbo can't translate)")
                transcribe_btn = gr.Button("🎙  Transcribe", variant="primary", size="lg", elem_id="transcribe-btn")
                status_md = gr.Markdown("Upload a video to begin.", elem_classes="status")
            with gr.Column(scale=5, elem_classes="step-card"):
                _step(2, "Review transcript", "One segment per line. Fix, add or remove words: timings re-align.")
                transcript_tb = gr.Textbox(
                    label="Transcript", lines=14, max_lines=14, interactive=True, show_label=False,
                    placeholder="The transcript appears here after transcription.",
                )
                output_script = gr.Radio(OUTPUT_SCRIPTS, value=d.output_script, label="Subtitle script",
                                         info="Convert Hindi to Roman (Hinglish), or English words to Devanagari")
                uppercase = gr.Checkbox(value=d.uppercase, label="UPPERCASE subtitles")

        # ---- Step 3: style + live preview
        with gr.Column(elem_classes="step-card"):
            _step(3, "Style & preview", "Start from a preset, then fine-tune. The preview updates as you go.")
            with gr.Row(equal_height=False):
                with gr.Column(scale=6):
                    with gr.Tabs():
                        with gr.Tab("🎨 Presets"):
                            preset_dd = gr.Radio(list_presets(), value="Classic", label="Click a preset to apply it",
                                                 info="Your subtitle script and video quality are kept")
                            preset_preview_cb = gr.Checkbox(
                                True, label="Show an animated preview of the selected preset",
                                info="Sample text on a neutral background; your video is previewed on the right")
                            preset_preview_vid = gr.Video(label="Preset preview", autoplay=True, loop=True,
                                                          height=270, interactive=False, buttons=[],
                                                          elem_id="preset-preview")
                            with gr.Row(equal_height=False, elem_id="save-row"):
                                preset_name = gr.Textbox(label="Save current style as", placeholder="My style",
                                                         scale=3)
                                save_preset_btn = gr.Button("💾 Save preset", scale=1)
                            with gr.Row():
                                apply_preset_btn = gr.Button("↺ Re-apply selected preset", size="sm")
                                delete_preset_btn = gr.Button("🗑 Delete selected ★ preset", size="sm",
                                                              variant="stop")
                            with gr.Column(elem_classes="preset-share"):
                                gr.Markdown("**Share & manage custom presets**: export to a `.json` file and import "
                                            "it on another machine or SubForge instance.",
                                            elem_classes="effect-help")
                                with gr.Row():
                                    export_sel_btn = gr.Button("⬇ Export selected ★ preset", size="sm")
                                    export_all_btn = gr.Button("⬇ Export all custom presets", size="sm")
                                    import_btn = gr.UploadButton("⬆ Import presets (.json)", size="sm",
                                                                 file_types=[".json"], file_count="single")
                                export_file = gr.File(label="Exported presets", visible=False, interactive=False)
                                reset_btn = gr.Button("⚠ Erase all custom presets", size="sm", variant="stop")
                                with gr.Column(visible=False) as reset_confirm:
                                    reset_msg = gr.Markdown(elem_classes="status")
                                    with gr.Row():
                                        reset_yes_btn = gr.Button("Yes, erase all", variant="stop", size="sm")
                                        reset_cancel_btn = gr.Button("Cancel", size="sm")
                        with gr.Tab("🔤 Font"):
                            font = gr.Dropdown([f.label for f in all_fonts], value=d.font, label="Font",
                                               info="Only fonts that can display the subtitle script are listed. "
                                                    "Click a sample to pick it.")
                            font_gallery = gr.Gallery(_gallery_items(all_fonts), columns=3, height=300,
                                                      allow_preview=False, show_label=False, object_fit="contain")
                            with gr.Row():
                                font_size = gr.Slider(24, 160, d.font_size, step=1, label="Size")
                                letter_spacing = gr.Slider(-5, 20, d.letter_spacing, step=0.5, label="Letter spacing")
                            with gr.Row():
                                bold = gr.Checkbox(d.bold, label="Faux bold")
                                italic = gr.Checkbox(d.italic, label="Italic")
                        with gr.Tab("🌈 Colors"):
                            with gr.Row():
                                primary_color = gr.ColorPicker(d.primary_color, label="Text")
                                highlight_color = gr.ColorPicker(d.highlight_color, label="Highlight")
                                outline_color = gr.ColorPicker(d.outline_color, label="Outline / box")
                                shadow_color = gr.ColorPicker(d.shadow_color, label="Shadow")
                            with gr.Row():
                                text_opacity = gr.Slider(0, 100, d.text_opacity, step=5, label="Text opacity %")
                                outline_opacity = gr.Slider(0, 100, d.outline_opacity, step=5,
                                                            label="Outline/box opacity %")
                                shadow_opacity = gr.Slider(0, 100, d.shadow_opacity, step=5, label="Shadow opacity %")
                            border_style = gr.Radio(BORDER_STYLES, value=d.border_style, label="Border style")
                            with gr.Row():
                                outline_width = gr.Slider(0, 24, d.outline_width, step=0.5,
                                                          label="Outline width / box padding")
                                shadow_depth = gr.Slider(0, 12, d.shadow_depth, step=0.5, label="Shadow depth")
                        with gr.Tab("📐 Layout"):
                            alignment = gr.Radio(list(ALIGNMENTS), value=d.alignment, label="Position on screen",
                                                 elem_id="align-grid")
                            with gr.Row():
                                margin_h = gr.Slider(0, 400, d.margin_h, step=5, label="Side margin")
                                margin_v = gr.Slider(0, 600, d.margin_v, step=5, label="Top/bottom margin")
                            with gr.Row():
                                max_words_per_line = gr.Slider(1, 12, d.max_words_per_line, step=1,
                                                               label="Max words per line")
                                max_chars_per_line = gr.Slider(6, 60, d.max_chars_per_line, step=1,
                                                               label="Max characters per line")
                        with gr.Tab("🎬 Line animation"):
                            entrance = gr.Radio(ENTRANCES, value=d.entrance, label="Entrance",
                                                info="How each line appears")
                            exit_ = gr.Radio(EXITS, value=d.exit, label="Exit", info="How each line leaves")
                            entrance_help = gr.Markdown(anim_help(d.entrance, d.exit), elem_classes="effect-help")
                            anim_ms = gr.Slider(80, 800, d.anim_ms, step=10, label="Entrance / exit duration (ms)",
                                                visible=False)
                            line_effects = gr.CheckboxGroup(LINE_EFFECTS, value=d.line_effects, label="Extras",
                                                            info="Combine freely")
                            fade_ms = gr.Slider(50, 600, d.fade_ms, step=10, label="Fade duration (ms)", visible=False)
                            with gr.Group(visible=False) as glow_group:
                                with gr.Row():
                                    glow_color = gr.ColorPicker(d.glow_color, label="Glow color")
                                    glow_strength = gr.Slider(2, 30, d.glow_strength, step=1, label="Glow strength")
                        with gr.Tab("✨ Word effects"):
                            word_effect = gr.Radio(WORD_EFFECTS, value=d.word_effect, label="Effect on the spoken word")
                            effect_help = gr.Markdown(WORD_EFFECT_HELP[d.word_effect], elem_classes="effect-help")
                            karaoke_mode = gr.Radio(list(KARAOKE_MODES), value=d.karaoke_mode, label="Karaoke style",
                                                    visible=False)
                            color_active_word = gr.Checkbox(d.color_active_word,
                                                            label="Also use the highlight color on the active word",
                                                            visible=False)
                            word_scale = gr.Slider(105, 180, d.word_scale, step=5, label="Pop size %", visible=False)
                            with gr.Group(visible=False) as box_group:
                                with gr.Row():
                                    box_color = gr.ColorPicker(d.box_color, label="Box color")
                                    box_padding = gr.Slider(2, 30, d.box_padding, step=1, label="Box padding")
                            with gr.Group(visible=False) as rotate_group:
                                with gr.Row():
                                    rotation_x = gr.Slider(-45, 45, d.rotation_x, step=5, label="Tilt X°")
                                    rotation_y = gr.Slider(-45, 45, d.rotation_y, step=5, label="Tilt Y°")
                                    rotation_z = gr.Slider(-45, 45, d.rotation_z, step=1, label="Rotate Z°")
                            shake_strength = gr.Slider(1, 15, d.shake_strength, step=1, label="Shake strength°",
                                                       visible=False)
                            spotlight_dim = gr.Slider(0, 90, d.spotlight_dim, step=5,
                                                      label="Inactive word opacity %", visible=False)
                with gr.Column(scale=4, elem_id="preview-col"):
                    preview_img = gr.Image(label="Live preview", interactive=False, height=400, buttons=[],
                                           elem_id="preview-img")
                    preview_time = gr.Slider(0, 10, 0, step=0.1, label="Preview at (seconds)", interactive=False)
                    with gr.Row():
                        refresh_btn = gr.Button("↻ Refresh frame")
                        clip_btn = gr.Button("▶ Play 4s clip", variant="primary")
                    gr.Markdown("Animations only show in the clip; the frame is a still.", elem_classes="effect-help")
                    preview_clip = gr.Video(label="Animated preview", visible=False, autoplay=True, height=300,
                                            interactive=False)

        # ---- Step 4: render
        with gr.Column(elem_classes="step-card"):
            _step(4, "Render", "Burn the subtitles into the video and download the subtitle files.")
            with gr.Row(equal_height=False):
                with gr.Column(scale=3):
                    video_quality = gr.Radio(list(VIDEO_QUALITIES), value=d.video_quality, label="Video quality")
                    render_btn = gr.Button("🔥  Render subtitled video", variant="primary", size="lg",
                                           interactive=False, elem_id="render-btn")
                    render_status = gr.Markdown("Available once the video is transcribed.", elem_classes="status")
                with gr.Column(scale=5):
                    result_video = gr.Video(label="Subtitled video", interactive=False, height=340)
                    downloads = gr.File(label="Downloads (video, .srt, .vtt, .ass)", file_count="multiple",
                                        interactive=False)

        style_components = dict(
            output_script=output_script, uppercase=uppercase, font=font, font_size=font_size, bold=bold, italic=italic,
            letter_spacing=letter_spacing, primary_color=primary_color, highlight_color=highlight_color,
            outline_color=outline_color, shadow_color=shadow_color, text_opacity=text_opacity,
            outline_opacity=outline_opacity, shadow_opacity=shadow_opacity, border_style=border_style,
            outline_width=outline_width, shadow_depth=shadow_depth, alignment=alignment, margin_h=margin_h,
            margin_v=margin_v, max_words_per_line=max_words_per_line, max_chars_per_line=max_chars_per_line,
            entrance=entrance, exit=exit_, anim_ms=anim_ms,
            line_effects=line_effects, fade_ms=fade_ms, glow_color=glow_color, glow_strength=glow_strength,
            word_effect=word_effect, karaoke_mode=karaoke_mode, color_active_word=color_active_word,
            word_scale=word_scale, box_color=box_color, box_padding=box_padding, rotation_x=rotation_x,
            rotation_y=rotation_y, rotation_z=rotation_z, shake_strength=shake_strength,
            spotlight_dim=spotlight_dim, video_quality=video_quality,
        )
        assert list(style_components) == StyleOptions.keys(), "UI controls must match StyleOptions fields"
        style_inputs = list(style_components.values())
        preview_inputs = [job_state, transcript_tb, preview_time, *style_inputs]

        # ---- wiring
        video_in.change(on_video_change, video_in,
                        [job_state, transcript_tb, status_md, render_btn, preview_img])

        transcribe_btn.click(
            do_transcribe, [video_in, model_dd, lang_radio, translate_cb, output_script, font],
            [job_state, transcript_tb, status_md, preview_time, font, font_gallery, font_labels_state, render_btn,
             render_status],
            concurrency_limit=1, concurrency_id="heavy",
        ).then(do_preview, preview_inputs, preview_img)

        output_script.change(font_updates, [job_state, transcript_tb, output_script, font],
                             [font, font_gallery, font_labels_state])
        font_gallery.select(on_gallery_select, font_labels_state, font)

        word_effect.change(on_word_effect, word_effect,
                           [effect_help, karaoke_mode, color_active_word, word_scale, box_group, rotate_group,
                            shake_strength, spotlight_dim])
        line_effects.change(on_line_effects, line_effects, [fade_ms, glow_group])
        gr.on([entrance.change, exit_.change], on_entrance_exit, [entrance, exit_], [anim_ms, entrance_help])

        live_triggers = [c.change for k, c in style_components.items() if k != "video_quality"]
        gr.on(live_triggers + [transcript_tb.blur, preview_time.release, refresh_btn.click],
              do_preview, preview_inputs, preview_img,
              trigger_mode="always_last", concurrency_limit=2, concurrency_id="preview", show_progress="minimal")
        clip_btn.click(do_preview_clip, preview_inputs, preview_clip, concurrency_limit=2, concurrency_id="preview")

        gr.on([preset_dd.input, apply_preset_btn.click], apply_preset,
              [preset_dd, job_state, transcript_tb, *style_inputs], style_inputs)
        preset_preview_inputs = [preset_preview_cb, preset_dd, job_state, transcript_tb, output_script]
        gr.on([preset_dd.change, preset_preview_cb.change, demo.load], do_preset_preview, preset_preview_inputs,
              preset_preview_vid, trigger_mode="always_last", concurrency_limit=2, concurrency_id="preview",
              show_progress="minimal")
        save_preset_btn.click(do_save_preset, [preset_name, *style_inputs], preset_dd)
        delete_preset_btn.click(do_delete_preset, preset_dd, preset_dd)
        export_sel_btn.click(do_export_selected, preset_dd, export_file)
        export_all_btn.click(do_export_all, None, export_file)
        import_btn.upload(do_import, [import_btn, preset_dd], preset_dd)
        reset_btn.click(do_reset_ask, None, [reset_confirm, reset_msg])
        reset_yes_btn.click(do_reset_confirm, preset_dd, [preset_dd, reset_confirm, export_file])
        reset_cancel_btn.click(lambda: gr.update(visible=False), None, reset_confirm)

        render_btn.click(do_render, [job_state, transcript_tb, *style_inputs],
                         [result_video, downloads, render_status], concurrency_limit=1, concurrency_id="heavy")

    with demo.route("Help", "/help"):
        gr.Navbar(main_page_name="Studio")
        gr.Markdown("[← Back to the studio](./)", elem_id="help-page")
        gr.Markdown(help_markdown(), elem_id="help-page")
    return demo


def main():
    config.LOGS_DIR.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s",
                        handlers=[logging.StreamHandler(), logging.FileHandler(config.LOGS_DIR / "app.log")])
    removed = pipeline.cleanup_old_jobs()
    if removed:
        log.info("Removed %d old job folders", removed)
    fonts.ensure_previews()
    preset_preview.prune()
    preset_preview.warm_up([(name, get_preset(name)) for name in BUILTIN_PRESETS])
    demo = build_ui()
    demo.queue(default_concurrency_limit=2, max_size=16).launch(
        server_port=config.SERVER_PORT, theme=THEME, css=CSS,
        allowed_paths=[str(config.JOBS_DIR), str(config.FONT_PREVIEWS_DIR), str(config.PRESET_PREVIEWS_DIR)],
    )


if __name__ == "__main__":
    main()
