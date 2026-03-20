import time
import functools
from .logging_config import get_logger
from .exceptions import EVotingException, DatabaseException

def log_method_execution(logger_name='info'):
    """Logs the entry, exit and execution time of a method."""
    def decorator(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            logger = get_logger(logger_name)
            method_name = func.__name__
            logger.debug(f"Executing {method_name}")
            start_time = time.time()
            try:
                result = func(*args, **kwargs)
                duration = time.time() - start_time
                logger.debug(f"Successfully executed {method_name} in {duration:.4f}s")
                return result
            except Exception as e:
                duration = time.time() - start_time
                logger.error(f"Failed to execute {method_name} after {duration:.4f}s: {e}", exc_info=True)
                raise
        return wrapper
    return decorator

def handle_exceptions(logger_name='errors'):
    """Catches standard exceptions and routes them through the logger."""
    def decorator(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            logger = get_logger(logger_name)
            try:
                return func(*args, **kwargs)
            except EVotingException as custom_e:
                raise custom_e
            except Exception as sys_e:
                logger.error(f"Unexpected error in {func.__name__}: {sys_e}", exc_info=True)
                raise EVotingException(f"System error: {str(sys_e)}") from sys_e
        return wrapper
    return decorator

def log_database_operation(logger_name='performance'):
    """Logs database operations."""
    def decorator(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            logger = get_logger(logger_name)
            start_time = time.time()
            try:
                result = func(*args, **kwargs)
                duration = time.time() - start_time
                logger.debug(f"DB operation {func.__name__} completed in {duration:.4f}s")
                return result
            except Exception as e:
                duration = time.time() - start_time
                logger.error(f"DB operation {func.__name__} failed after {duration:.4f}s: {e}", exc_info=True)
                raise DatabaseException(f"Database error in {func.__name__}: {str(e)}") from e
        return wrapper
    return decorator
