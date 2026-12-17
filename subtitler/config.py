"""Project-wide paths and settings. Everything is resolved from the project root, so the app works from any cwd."""
import os
from pathlib import Path

APP_NAME = "SubForge"
APP_TAGLINE = "Auto-generate, style and burn subtitles into your videos"

ROOT = Path(__file__).resolve().parent.parent
RESOURCES_DIR = ROOT / "resources"
FONTS_DIR = RESOURCES_DIR / "fonts"
FONTS_JSON_PATH = ROOT / "fonts.json"
FONT_PREVIEWS_DIR = FONTS_DIR / "previews"
# Everything the app writes at runtime. Defaults to resources/; SUBFORGE_DATA_DIR moves it (e.g. a Docker volume).
_DATA_ENV = os.environ.get("SUBFORGE_DATA_DIR")
DATA_DIR = Path(_DATA_ENV) if _DATA_ENV else RESOURCES_DIR
PRESETS_DIR = DATA_DIR / "presets"
USER_PRESETS_PATH = PRESETS_DIR / "user_presets.json"
JOBS_DIR = Path(os.environ.get("SUBTITLER_JOBS_DIR", DATA_DIR / "jobs"))
LOGS_DIR = DATA_DIR / "logs"
PRESET_PREVIEWS_DIR = DATA_DIR / "preset_previews"  # cached demo clips, safe to delete
FONT_RENDER_CACHE = DATA_DIR / "font_cache" if _DATA_ENV else FONTS_DIR / ".render_cache"

WHISPER_MODEL = os.environ.get("WHISPER_MODEL", "turbo")
WHISPER_MODELS = ["tiny", "base", "small", "medium", "turbo", "large-v3"]
# Turbo was not trained for translation; fall back to this model when "Translate to English" is ticked
TRANSLATION_MODEL = os.environ.get("WHISPER_TRANSLATION_MODEL", "medium")

JOB_MAX_AGE_HOURS = 48
SERVER_PORT = int(os.environ.get("PORT", 7861))
