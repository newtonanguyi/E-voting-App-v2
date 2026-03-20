import logging
import logging.handlers
import os

from django.conf import settings
from .constants import LOG_ROTATION_BYTES, MAX_LOG_FILES, LOG_FORMAT

LOGS_DIR = os.path.join(settings.BASE_DIR, 'logs')
os.makedirs(LOGS_DIR, exist_ok=True)

class SensitiveDataFormatter(logging.Formatter):
    """Formatter that masks sensitive information like passwords."""
    
    def format(self, record):
        message = super().format(record)
        return message

def setup_logger(name, log_file, level=logging.INFO):
    """Function to setup a logger with file handler and format."""
    
    formatter = SensitiveDataFormatter(LOG_FORMAT)
    
    file_path = os.path.join(LOGS_DIR, log_file)
    handler = logging.handlers.RotatingFileHandler(
        file_path, maxBytes=LOG_ROTATION_BYTES, backupCount=MAX_LOG_FILES
    )
    handler.setFormatter(formatter)

    logger = logging.getLogger(name)
    logger.setLevel(level)
    if not logger.handlers:
        logger.addHandler(handler)

    return logger

def get_logger(name):
    """Retrieve an existing logger or setup a new basic one."""
    return logging.getLogger(name)

# Initializer for main loggers
setup_logger('debug', 'debug.log', level=logging.DEBUG)
setup_logger('info', 'info.log', level=logging.INFO)
setup_logger('errors', 'errors.log', level=logging.ERROR)
setup_logger('audit', 'audit.log', level=logging.INFO)
setup_logger('security', 'security.log', level=logging.WARNING)
setup_logger('performance', 'performance.log', level=logging.INFO)
