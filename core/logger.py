"""
core/logger.py — Centralized Logging for RoboVAI Boost 360 Pro
• Rotating file log (max 2 MB, 3 backups) → error.log beside the app
• Stream handler for development (suppressed in frozen .exe)
• Thread-safe singleton
"""
import logging
import sys
from logging.handlers import RotatingFileHandler

from core.paths import get_runtime_file

# ── Constants ───────────────────────────────────────────────────────────────
LOG_MAX_BYTES = 2 * 1024 * 1024   # 2 MB
LOG_BACKUP_COUNT = 3
LOG_FILE = get_runtime_file("error.log")
LOG_FORMAT = "%(asctime)s [%(levelname)-8s] %(name)s: %(message)s"
DATE_FORMAT = "%Y-%m-%d %H:%M:%S"

# ── Singleton ────────────────────────────────────────────────────────────────
_initialized = False


def get_logger(name: str = "robovai") -> logging.Logger:
    """Return a named logger, initializing handlers once."""
    global _initialized
    logger = logging.getLogger(name)

    if _initialized:
        return logger

    _initialized = True
    logger.setLevel(logging.DEBUG)

    # Rotating file handler
    try:
        fh = RotatingFileHandler(
            LOG_FILE,
            maxBytes=LOG_MAX_BYTES,
            backupCount=LOG_BACKUP_COUNT,
            encoding="utf-8"
        )
        fh.setLevel(logging.WARNING)
        fh.setFormatter(logging.Formatter(LOG_FORMAT, DATE_FORMAT))
        logger.addHandler(fh)
    except Exception:
        pass   # Can't write to disk — silent fail

    # Console handler (only in dev, not in frozen exe)
    if not getattr(sys, "frozen", False):
        ch = logging.StreamHandler(sys.stdout)
        ch.setLevel(logging.DEBUG)
        ch.setFormatter(logging.Formatter(LOG_FORMAT, DATE_FORMAT))
        logger.addHandler(ch)

    return logger


# ── Global uncaught-exception hook ──────────────────────────────────────────
def install_global_exception_handler():
    """Catch and log all unhandled exceptions instead of crashing silently."""
    log = get_logger("robovai.crash")

    def _handler(exc_type, exc_value, exc_tb):
        if issubclass(exc_type, KeyboardInterrupt):
            sys.__excepthook__(exc_type, exc_value, exc_tb)
            return
        log.critical("Unhandled exception", exc_info=(exc_type, exc_value, exc_tb))

    sys.excepthook = _handler
    log.debug("Global exception handler installed.")


# ── Thread exception hook (Python 3.8+) ─────────────────────────────────────
def install_thread_exception_handler():
    import threading
    log = get_logger("robovai.thread")

    def _thread_hook(args):
        if args.exc_type is SystemExit:
            return
        log.critical(
            f"Unhandled exception in thread [{args.thread.name}]",
            exc_info=(args.exc_type, args.exc_value, args.exc_traceback)
        )

    threading.excepthook = _thread_hook
    log.debug("Thread exception handler installed.")
