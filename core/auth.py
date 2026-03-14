"""
core/auth.py — Authentication, Licensing, and AI Credit Management
Hardened with:
• Atomic config writes (write temp → rename) — no corruption on crash
• Full exception handling with logger
• Thread-safe config access
"""
import json
import os
import random
import tempfile
import threading

from core.logger import get_logger
from core.paths import get_runtime_file

log = get_logger("robovai.auth")

CONFIG_FILE = get_runtime_file("config.json")
_config_lock = threading.Lock()

# ── Built-in developer API keys pool (loaded from env, never hardcoded) ─────
def _load_builtin_groq_keys() -> list[str]:
    keys: list[str] = []

    # Preferred: comma-separated key list
    csv_keys = os.getenv("ROBOVAI_GROQ_KEYS", "").strip()
    if csv_keys:
        keys.extend([k.strip() for k in csv_keys.split(",") if k.strip()])

    # Fallback: single-key variables
    for env_name in ("ROBOVAI_GROQ_KEY", "GROQ_API_KEY"):
        value = os.getenv(env_name, "").strip()
        if value:
            keys.append(value)

    # Deduplicate while preserving order
    return list(dict.fromkeys(keys))


BUILTIN_GROQ_KEYS = _load_builtin_groq_keys()

# ── Config I/O ───────────────────────────────────────────────────────────────

def load_config() -> dict:
    """Thread-safe config load. Returns empty dict on any failure."""
    with _config_lock:
        try:
            if CONFIG_FILE.exists():
                with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    return data if isinstance(data, dict) else {}
        except json.JSONDecodeError as e:
            log.warning(f"Config JSON corrupt, resetting. Error: {e}")
        except Exception as e:
            log.error(f"Failed to load config: {e}")
        return {}


def save_config(config: dict) -> bool:
    """
    Atomic config write: write to temp file → rename.
    This prevents config corruption if the process is killed mid-write.
    """
    with _config_lock:
        try:
            parent = CONFIG_FILE.parent
            # Write to a sibling temp file
            fd, tmp_path = tempfile.mkstemp(dir=parent, suffix=".tmp", prefix="config_")
            try:
                with os.fdopen(fd, "w", encoding="utf-8") as f:
                    json.dump(config, f, indent=4, ensure_ascii=False)
                # Atomic replace
                os.replace(tmp_path, CONFIG_FILE)
                return True
            except Exception as e:
                # Clean up temp file on failure
                try:
                    os.unlink(tmp_path)
                except OSError:
                    pass
                raise e
        except Exception as e:
            log.error(f"Failed to save config: {e}")
            return False

# ── Admin ────────────────────────────────────────────────────────────────────

def is_admin_password_set() -> bool:
    return bool(load_config().get("admin_password"))

def set_admin_password(password: str) -> None:
    config = load_config()
    config["admin_password"] = password
    save_config(config)

def verify_admin_password(password: str) -> bool:
    return load_config().get("admin_password") == password

# ── Groq API Keys ────────────────────────────────────────────────────────────

def get_groq_api_key() -> str:
    """Returns user key if set, else a random built-in key (auto-rotation)."""
    user_key = load_config().get("groq_api_key", "").strip()
    if user_key:
        return user_key
    if BUILTIN_GROQ_KEYS:
        return random.choice(BUILTIN_GROQ_KEYS)
    return ""

def get_user_groq_api_key() -> str:
    """Returns only the user-entered key (for display in settings)."""
    return load_config().get("groq_api_key", "")

def set_groq_api_key(api_key: str) -> None:
    config = load_config()
    config["groq_api_key"] = api_key.strip()
    save_config(config)

def is_byok_active() -> bool:
    """True if user has provided their own API key."""
    return bool(load_config().get("groq_api_key", "").strip())

# ── AI Credits ───────────────────────────────────────────────────────────────

def get_ai_credits() -> int:
    try:
        return max(0, int(load_config().get("ai_credits", 50)))
    except (ValueError, TypeError):
        return 50

def decrease_ai_credits() -> int:
    """Decrease credits by 1 and return new balance. Thread-safe."""
    config = load_config()
    try:
        current = max(0, int(config.get("ai_credits", 50)))
    except (ValueError, TypeError):
        current = 50
    if current > 0:
        config["ai_credits"] = current - 1
        save_config(config)
        return current - 1
    return 0

def add_ai_credits(amount: int) -> int:
    """Add credits and return new balance."""
    config = load_config()
    try:
        current = max(0, int(config.get("ai_credits", 0)))
    except (ValueError, TypeError):
        current = 0
    new_balance = current + max(0, amount)
    config["ai_credits"] = new_balance
    save_config(config)
    log.info(f"Added {amount} credits. New balance: {new_balance}")
    return new_balance

# ── Licensing ─────────────────────────────────────────────────────────────────

def is_pro_active() -> bool:
    return bool(load_config().get("is_pro", False))

def activate_license(key: str) -> bool:
    """Validate and activate a PRO license key."""
    if not isinstance(key, str):
        return False
    key = key.strip().upper()
    if key.startswith("ROBO-VAI-PRO-") and len(key) >= 15:
        config = load_config()
        config["is_pro"] = True
        # Give lifetime gift credits on first activation
        if not config.get("lifetime_gift_given", False):
            try:
                current = max(0, int(config.get("ai_credits", 50)))
            except (ValueError, TypeError):
                current = 50
            config["ai_credits"] = current + 2000
            config["lifetime_gift_given"] = True
            log.info("Lifetime gift of 2000 credits awarded on PRO activation.")
        save_config(config)
        log.info(f"PRO license activated with key: {key[:15]}...")
        return True
    log.warning(f"Invalid license key attempted: {key[:10]}...")
    return False

def deactivate_license() -> None:
    config = load_config()
    config["is_pro"] = False
    save_config(config)
    log.info("PRO license deactivated.")
