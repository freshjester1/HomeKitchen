"""Make the application importable both in the checkout and inside Docker."""
from pathlib import Path
import sys
ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / 'app' if (ROOT / 'app').is_dir() else ROOT
sys.path.insert(0, str(APP))
