# Logging Setup & Architecture

The logging setup for the E-Voting standardizes how logs are captured, formatted, and rotated across the application. 

## Initialization Map

The entire system relies on `core/logging_config.py`.
It utilizes the standard Python `logging` library, but overrides formatters and handlers to output JSON-friendly, masked logs strictly bounded by file sizes constraints.

### The Setup
1. **Import:** `import core.logging_config` is run at the bottom of `evoting/settings.py`.
2. **Directory:** The module checks if a local `logs/` directory exists, and creates it if not.
3. **Formatters:** The script binds the `SensitiveDataFormatter` to all handlers. 

## The SensitiveDataFormatter

To comply with database and user security, `SensitiveDataFormatter` runs a Regex substitution on all output logs to prevent leaking:
* Passwords
* Tokens
* National IDs
* Voter Card numbers

## Loggers Available

When you need to log something in a new module, ALWAYS import `get_logger` from our custom config:

```python
from core.logging_config import get_logger

# 1. Main Informational Logger
logger = get_logger('info')
logger.info("A standard event occurred.")

# 2. Security Logger (for auth failures, token misreads)
sec_logger = get_logger('security')
sec_logger.warning("Voter tried accessing admin panel.")

# 3. Audit Logger (for administrative critical actions)
audit_logger = get_logger('audit')
audit_logger.info("Admin deleted polling station.")

# 4. Diagnostics & Error Loggers
err_logger = get_logger('errors')
err_logger.error("Something broke", exc_info=True)
```

## Maintenance & Rotation

The log files will naturally grow big. To prevent server disk saturation, the system utilizes `RotatingFileHandler`.
Each log is capped at *5MB*, and rotating saves up to *5 backup files* before deleting the oldest records.
You do not need to configure an external Logrotate cronjob for this setup.
