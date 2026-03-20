# E-Voting Application Error Codes Reference

This document provides a comprehensive list of the standardized error codes used throughout the E-voting application API. When an error occurs, the API returns a structured JSON response containing one of the codes below.

## Standard Error Response Format
```json
{
  "success": false,
  "error": {
    "code": "ERROR_CODE_HERE",
    "message": "Human-readable description of the error.",
    "details": {} // Optional field for validation errors or specific context
  },
  "metadata": {
    "timestamp": "2023-10-27T10:00:00Z",
    "correlation_id": "req-12345-abcde"
  }
}
```

## Error Codes

### 1. Authentication & Authorization
| Error Code | HTTP Status | Description |
| :--- | :--- | :--- |
| `INVALID_CREDENTIALS` | 401 Unauthorized | The provided username, voter card number, or password is incorrect. |
| `AUTHENTICATION_FAILED` | 401 Unauthorized | General authentication failure or missing/invalid JWT token. |
| `ACCOUNT_DEACTIVATED` | 403 Forbidden | The user account has been disabled or deactivated by an administrator. |
| `UNVERIFIED_VOTER` | 403 Forbidden | The voter account is pending verification and cannot cast votes yet. |
| `ACCESS_DENIED` | 403 Forbidden | The authenticated user does not have the required role or permissions for the action. |

### 2. Validation & Registration
| Error Code | HTTP Status | Description |
| :--- | :--- | :--- |
| `VALIDATION_ERROR` | 400 Bad Request | Payload validation failed. Check the `details` object for specific field errors. |
| `DUPLICATE_RECORD` | 409 Conflict | Attempting to create a record (like National ID or Username) that already exists. |
| `INVALID_FORMAT` | 400 Bad Request | A submitted field does not meet length or formatting requirements. |
| `PASSWORD_MISMATCH` | 400 Bad Request | The provided password confirmations do not match. |
| `UNDERAGE` | 400 Bad Request | The registered user/candidate does not meet the minimum age requirement. |
| `OVERAGE` | 400 Bad Request | The registered candidate exceeds the maximum age limit. |
| `CRIMINAL_RECORD` | 400 Bad Request | The candidate was flagged for having a criminal record. |

### 3. Voting & Election Core Rules
| Error Code | HTTP Status | Description |
| :--- | :--- | :--- |
| `POLL_NOT_OPEN` | 403 Forbidden | Attempting to vote on a poll that is currently closed, paused, or ended. |
| `ALREADY_VOTED` | 409 Conflict | The voter has already cast a ballot for the given poll ID. |
| `INVALID_CANDIDATE` | 400 Bad Request | The selected candidate is invalid, not assigned to the poll, or not in the specific position. |
| `EXCEEDED_MAX_WINNERS` | 400 Bad Request | Voting for more candidates than allowed for a single position. |
| `INVALID_VOTE` | 400 Bad Request | Selecting a candidate while simultaneously attempting to "abstain". |

### 4. General application and Database
| Error Code | HTTP Status | Description |
| :--- | :--- | :--- |
| `RESOURCE_NOT_FOUND` | 404 Not Found | The requested record (poll, station, user, etc.) does not exist. |
| `DATABASE_ERROR` | 500 Internal Server Error | A critical database operation failed (e.g., Integrity Constraint). Logs capture details. |
| `INTERNAL_ERROR` | 500 Internal Server Error | An unexpected server-side exception occurred. Use the `correlation_id` to trace the log. |
| `INVALID_ACTION` | 400 Bad Request | The requested action (like opening an already open poll) is illogical or disallowed. |
