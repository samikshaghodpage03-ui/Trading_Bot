"""
Central logging configuration.

- All API requests, responses, and errors are logged to a rotating file
  (logs/trading_bot.log) as well as the console.
- Log format includes timestamp, level, logger name, and message so log
  files are easy to grep/audit later.
"""

import logging
import os
from logging.handlers import RotatingFileHandler

from bot.config import LOG_DIR, LOG_FILE


def setup_logger(name: str = "trading_bot") -> logging.Logger:
    os.makedirs(LOG_DIR, exist_ok=True)

    logger = logging.getLogger(name)

    if logger.handlers:
        # Avoid attaching duplicate handlers if setup_logger() is called twice.
        return logger

    logger.setLevel(logging.DEBUG)

    formatter = logging.Formatter(
        fmt="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    # Rotating file handler: keeps log files from growing unbounded.
    file_handler = RotatingFileHandler(
        LOG_FILE, maxBytes=2_000_000, backupCount=3, encoding="utf-8"
    )
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(formatter)

    # Console handler: keep console output at INFO+ so it isn't noisy.
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.INFO)
    console_handler.setFormatter(formatter)

    logger.addHandler(file_handler)
    logger.addHandler(console_handler)

    return logger