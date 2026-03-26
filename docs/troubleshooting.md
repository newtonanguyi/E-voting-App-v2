# E-Voting Application Troubleshooting Guide

This guide is intended for developers and system administrators debugging the E-Voting application. With the structured logging and correlation IDs introduced, tracing an issue is straightforward.

## 1. Using Correlation IDs

Every incoming HTTP request is assigned a unique `X-Correlation-ID` heading. If the client does not provide one, the `RequestLoggingMiddleware` generates a UUID.
This ID is extremely useful for tracing an entire request lifecycle.

### How to trace an error:
If a user reports an error (or you see a 500 Internal Server error in monitoring):
1. Extract the `correlation_id` from the API response payload that the user received, or find the timestamp in the `logs/errors.log`.
2. Grep the `logs/info.log` and `logs/errors.log` utilizing that specific correlation ID.
   ```bash
   grep "req-12345-abcde" logs/info.log logs/errors.log
   ```
3. You will see the complete sequential flow:
   - `[INFO] [req-12345-abcde] Incoming POST /api/voting/cast/`
   - `[INFO] [req-12345-abcde] VoteCastingService.cast execution started`
   - `[ERROR] [req-12345-abcde] Error casting vote: IntegrityError...`

## 2. Reading the Log Files

The application writes logs to the `logs/` directory (created automatically). Ensure you are checking the correct file:

* **info.log:** General application flow, standard logins, successful registrations, polls opened/closed.
* **errors.log:** Any caught `Exception` that interrupts the system, 500 errors, stack traces.
* **security.log:** Authentication failures, unauthorized access attempts, anomalous password resets.
* **audit.log:** Critical state changes (e.g., Administrator changing a Poll from OPEN to CLOSED).
* **performance.log:** Tracing database query bottlenecks. Long-running queries logged by `@log_database_operation`.

## 3. Dealing with Common Errors

### Serialization/Validation (`400 Bad Request`)
If you see repeated Validation Errors in `info.log` or `security.log`, it means malformed data is pushing through.
* **Check:** Look at the `details` dictionary in the JSON response, or review the Serializer's `.validate()` method logic.

### Missing Permissions (`403 Forbidden`)
If users are receiving `ACCESS_DENIED` continuously.
* **Check:** Ensure that the user's role allows them to access the view. Review the `permission_classes` on the target View setup (e.g., `IsAdminUser` vs `IsVerifiedVoter`).

### Missing Log Output
If nothing is being written to the logs.
* **Check:** Verify `settings.py` is successfully importing `core.logging_config`. 
* **Check:** Verify `logs/` folder has correct write permissions for the Django runtime user.
