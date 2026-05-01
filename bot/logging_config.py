"""
bot/logging_config.py
Configures structured logging to both console (INFO+) and a rotating
file (DEBUG+) so nothing useful is ever lost.
"""

import logging
import logging.handlers
import os
from pathlib import Path

LOG_DIR  = Path("logs")
LOG_FILE = LOG_DIR / "trading_bot.log"

# Max 5 MB per file, keep last 3 backups
MAX_BYTES    = 5 * 1024 * 1024
BACKUP_COUNT = 3

_CONSOLE_FMT = "%(levelname)-8s  %(message)s"
_FILE_FMT    = "%(asctime)s  %(levelname)-8s  %(name)s  —  %(message)s"
_DATE_FMT    = "%Y-%m-%d %H:%M:%S"


def setup_logging(verbose: bool = False) -> None:
    """
    Call once at application start.
    verbose=True lowers the console threshold to DEBUG.
    """
    LOG_DIR.mkdir(exist_ok=True)

    root = logging.getLogger()
    root.setLevel(logging.DEBUG)          # capture everything at root

    # ── Console handler ────────────────────────────────────────────────
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.DEBUG if verbose else logging.INFO)
    console_handler.setFormatter(
        logging.Formatter(_CONSOLE_FMT)
    )

    # ── Rotating file handler ──────────────────────────────────────────
    file_handler = logging.handlers.RotatingFileHandler(
        LOG_FILE,
        maxBytes=MAX_BYTES,
        backupCount=BACKUP_COUNT,
        encoding="utf-8",
    )
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(
        logging.Formatter(_FILE_FMT, datefmt=_DATE_FMT)
    )

    # Suppress overly chatty third-party loggers
    logging.getLogger("urllib3").setLevel(logging.WARNING)
    logging.getLogger("requests").setLevel(logging.WARNING)

    root.addHandler(console_handler)
    root.addHandler(file_handler)

    logging.getLogger("trading_bot").info(
        "Logging initialised — file: %s  verbose: %s", LOG_FILE, verbose
    )