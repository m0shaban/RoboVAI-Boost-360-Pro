import os
import json
import sys

# Get app root directory
def get_app_root():
    try:
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return base_path

LOCALES_DIR = os.path.join(get_app_root(), "locales")

_translations = {}
_current_lang = "ar"

def init_i18n(lang="ar"):
    global _translations, _current_lang
    _current_lang = lang
    
    file_path = os.path.join(LOCALES_DIR, f"{lang}.json")
    
    if os.path.exists(file_path):
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                _translations = json.load(f)
        except Exception as e:
            print(f"Error loading {lang}.json: {e}")
            _translations = {}
    else:
        _translations = {}

def get_text(key, **kwargs):
    text = _translations.get(key, key)
    if kwargs:
        try:
            text = text.format(**kwargs)
        except Exception:
            pass
    return text

def _(key, **kwargs):
    """Shorthand for get_text"""
    return get_text(key, **kwargs)

def is_rtl():
    """Returns True if the current language is Right-to-Left (e.g., Arabic)."""
    return _current_lang == "ar"

def get_current_lang():
    return _current_lang
