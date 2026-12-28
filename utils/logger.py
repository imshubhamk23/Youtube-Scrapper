import logging
import os
from datetime import datetime
from config.settings import Config

def setup_logger(name, log_file=None, level=logging.INFO):
    """Set up a logger with file and console handlers."""

    log_dir = Config.LOG_DIR
    os.makedirs(log_dir, exist_ok=True)

    if log_file is None:
        log_file = f"{name}.log"

    logger = logging.getLogger(name)
    logger.setLevel(level)

    if logger.handlers:
        return logger

    file_path = os.path.join(log_dir, log_file)
    file_handler = logging.FileHandler(file_path)
    file_handler.setLevel(level)

    console_handler = logging.StreamHandler()
    console_handler.setLevel(level)

    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    file_handler.setFormatter(formatter)
    console_handler.setFormatter(formatter)

    logger.addHandler(file_handler)
    logger.addHandler(console_handler)

    return logger

def get_logger(name):
    """Get an existing logger or create a new one."""
    return logging.getLogger(name)