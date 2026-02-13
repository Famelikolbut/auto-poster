import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent
CACHE_DIR = BASE_DIR / "cache"
OUTPUT_DIR = BASE_DIR / "output"
FONTS_DIR = BASE_DIR / "fonts"

CACHE_DIR.mkdir(exist_ok=True)
OUTPUT_DIR.mkdir(exist_ok=True)
FONTS_DIR.mkdir(exist_ok=True)

GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY", "")
STABILITY_API_KEY = os.getenv("STABILITY_API_KEY", "")
HEADLESS = os.getenv("HEADLESS", "true").lower() == "true"
REQUEST_DELAY = float(os.getenv("REQUEST_DELAY", "1.5"))
