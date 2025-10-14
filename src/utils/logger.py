import logging
import sys
from datetime import datetime
from pathlib import Path
from typing import Optional

class ColoredFormatter(logging.Formatter):
    COLORS = {
        'DEBUG': '\033[36m',    # Cyan
        'INFO': '\033[32m',     # Green  
        'WARNING': '\033[33m',  # Yellow
        'ERROR': '\033[31m',    # Red
        'CRITICAL': '\033[35m', # Magenta
    }
    RESET = '\033[0m'
    
    def format(self, record):
        color = self.COLORS.get(record.levelname, self.RESET)
        record.levelname = f"{color}{record.levelname}{self.RESET}"
        return super().format(record)

class LoggerConfig:
    def __init__(self, 
                 name: str = "ipv6_scanner",
                 level: int = logging.INFO,
                 log_to_file: bool = True,
                 log_file_path: Optional[str] = None):
        self.name = name
        self.level = level
        self.log_to_file = log_to_file
        self.log_file_path = log_file_path or self._get_default_log_path()
        
    def _get_default_log_path(self) -> str:
        logs_dir = Path("logs")
        logs_dir.mkdir(exist_ok=True)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        return str(logs_dir / f"ipv6_scanner_{timestamp}.log")

def setup_logger(config: LoggerConfig) -> logging.Logger:
    logger = logging.getLogger(config.name)
    
    if logger.handlers:
        return logger
    
    logger.setLevel(config.level)
    
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(logging.INFO)
    
    console_format = ColoredFormatter(
        '%(asctime)s | %(levelname)s | %(name)s | %(message)s',
        datefmt='%H:%M:%S'
    )
    console_handler.setFormatter(console_format)
    logger.addHandler(console_handler)
    
    if config.log_to_file:
        file_handler = logging.FileHandler(config.log_file_path, encoding='utf-8')
        file_handler.setLevel(logging.DEBUG)
        
        file_format = logging.Formatter(
            '%(asctime)s | %(levelname)s | %(name)s:%(lineno)d | %(funcName)s | %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        file_handler.setFormatter(file_format)
        logger.addHandler(file_handler)
    
    logger.info(f"Logger initialized for {config.name}")
    if config.log_to_file:
        logger.info(f"Log file: {config.log_file_path}")
    
    return logger

_default_config = LoggerConfig()
_default_logger = setup_logger(_default_config)

def get_logger(name: str) -> logging.Logger:
    if name == __name__ or name.startswith('src.'):
        return _default_logger
    
    child_logger = _default_logger.getChild(name.split('.')[-1])
    return child_logger

class ProgressLogger:
    def __init__(self, total_items: int, logger: logging.Logger, description: str = "Processing"):
        self.total_items = total_items
        self.current_item = 0
        self.logger = logger
        self.description = description
        self.start_time = datetime.now()
    
    def update(self, increment: int = 1, item_name: str = "") -> None:
        self.current_item += increment
        progress_percent = (self.current_item / self.total_items) * 100
        
        elapsed_time = datetime.now() - self.start_time
        if self.current_item > 0:
            avg_time_per_item = elapsed_time.total_seconds() / self.current_item
            eta_seconds = avg_time_per_item * (self.total_items - self.current_item)
            eta_minutes = int(eta_seconds // 60)
            eta_seconds = int(eta_seconds % 60)
            eta_str = f" | ETA: {eta_minutes:02d}:{eta_seconds:02d}"
        else:
            eta_str = ""
        
        status_msg = f"{self.description}: {self.current_item}/{self.total_items} ({progress_percent:.1f}%){eta_str}"
        if item_name:
            status_msg += f" | {item_name}"
        
        self.logger.info(status_msg)
    
    def complete(self) -> None:
        total_time = datetime.now() - self.start_time
        total_minutes = int(total_time.total_seconds() // 60)
        total_seconds = int(total_time.total_seconds() % 60)
        
        self.logger.info(f"{self.description} completed! {self.total_items} items in {total_minutes:02d}:{total_seconds:02d}")

class PerformanceLogger:
    def __init__(self, logger: logging.Logger, operation_name: str):
        self.logger = logger
        self.operation_name = operation_name
        self.start_time = None
    
    def __enter__(self):
        self.start_time = datetime.now()
        self.logger.debug(f"Starting {self.operation_name}")
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        if self.start_time:
            duration = datetime.now() - self.start_time
            duration_ms = duration.total_seconds() * 1000
            
            if exc_type is None:
                self.logger.debug(f"{self.operation_name} completed in {duration_ms:.1f}ms")
            else:
                self.logger.error(f"{self.operation_name} failed after {duration_ms:.1f}ms: {exc_val}")

def log_method_calls(func):
    def wrapper(*args, **kwargs):
        logger = get_logger(func.__module__)
        class_name = args[0].__class__.__name__ if args and hasattr(args[0], '__class__') else ''
        method_name = f"{class_name}.{func.__name__}" if class_name else func.__name__
        
        with PerformanceLogger(logger, method_name):
            return func(*args, **kwargs)
    
    return wrapper
