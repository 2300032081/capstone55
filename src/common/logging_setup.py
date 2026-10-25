"""
ROBO-28 Logging Configuration

Provides console + rotating file logging with per-run log paths.
"""

import logging
import sys
from pathlib import Path
from logging.handlers import RotatingFileHandler
from datetime import datetime


def setup_logging(
    run_id: str = None,
    log_dir: Path = None,
    console_level: int = logging.INFO,
    file_level: int = logging.DEBUG,
    max_bytes: int = 10 * 1024 * 1024,  # 10 MB
    backup_count: int = 5,
) -> logging.Logger:
    """
    Setup logging with console and rotating file handlers.
    
    Args:
        run_id: Unique run identifier (defaults to timestamp)
        log_dir: Directory for log files (defaults to logs/)
        console_level: Console logging level
        file_level: File logging level
        max_bytes: Max size of each log file before rotation
        backup_count: Number of backup log files to keep
    
    Returns:
        Configured logger
    """
    # Generate run ID if not provided
    if run_id is None:
        run_id = datetime.utcnow().strftime("run_%Y%m%d_%H%M%S")
    
    # Determine log directory
    if log_dir is None:
        log_dir = Path("logs")
    log_dir.mkdir(parents=True, exist_ok=True)
    
    # Log file path
    log_file = log_dir / f"{run_id}.log"
    
    # Create logger
    logger = logging.getLogger("robo28")
    logger.setLevel(logging.DEBUG)  # Capture everything, handlers will filter
    
    # Remove existing handlers to avoid duplicates
    logger.handlers.clear()
    
    # Format
    detailed_formatter = logging.Formatter(
        "[%(asctime)s] %(levelname)-8s [%(name)s.%(funcName)s:%(lineno)d] %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S"
    )
    console_formatter = logging.Formatter(
        "[%(levelname)-8s] %(message)s"
    )
    
    # Console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(console_level)
    console_handler.setFormatter(console_formatter)
    logger.addHandler(console_handler)
    
    # File handler (rotating)
    file_handler = RotatingFileHandler(
        log_file,
        maxBytes=max_bytes,
        backupCount=backup_count,
        encoding='utf-8'
    )
    file_handler.setLevel(file_level)
    file_handler.setFormatter(detailed_formatter)
    logger.addHandler(file_handler)
    
    logger.info(f"Logging initialized for run: {run_id}")
    logger.info(f"Log file: {log_file}")
    
    return logger


def get_logger(name: str = None) -> logging.Logger:
    """
    Get a child logger for a specific module.
    
    Args:
        name: Logger name (e.g., "data.loader")
    
    Returns:
        Logger instance
    """
    if name:
        return logging.getLogger(f"robo28.{name}")
    return logging.getLogger("robo28")
