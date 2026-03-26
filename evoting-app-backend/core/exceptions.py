class EVotingException(Exception):
    """Base exception for all custom E-Voting exceptions."""
    def __init__(self, message="An error occurred", code="UNKNOWN_ERROR"):
        self.message = message
        self.code = code
        super().__init__(self.message)

class AuthenticationException(EVotingException):
    def __init__(self, message="Authentication failed", code="AUTH_FAILED"):
        super().__init__(message, code)

class InvalidCredentialsException(AuthenticationException):
    def __init__(self, message="Username or password is incorrect", code="INVALID_CREDENTIALS"):
        super().__init__(message, code)

class AccountDeactivatedException(AuthenticationException):
    def __init__(self, message="Account is deactivated", code="ACCOUNT_DEACTIVATED"):
        super().__init__(message, code)

class AccountNotVerifiedException(AuthenticationException):
    def __init__(self, message="Account is not verified", code="ACCOUNT_NOT_VERIFIED"):
        super().__init__(message, code)

class ValidationException(EVotingException):
    def __init__(self, message="Validation error", code="VALIDATION_ERROR"):
        super().__init__(message, code)

class DuplicateRecordException(ValidationException):
    def __init__(self, message="Record already exists", code="DUPLICATE_RECORD"):
        super().__init__(message, code)

class InvalidStateException(ValidationException):
    def __init__(self, message="Invalid state for this operation", code="INVALID_STATE"):
        super().__init__(message, code)

class AuthorizationException(EVotingException):
    def __init__(self, message="Authorization failed", code="UNAUTHORIZED"):
        super().__init__(message, code)

class InsufficientPermissionsException(AuthorizationException):
    def __init__(self, message="Insufficient permissions", code="INSUFFICIENT_PERMISSIONS"):
        super().__init__(message, code)

class ResourceException(EVotingException):
    def __init__(self, message="Resource error", code="RESOURCE_ERROR"):
        super().__init__(message, code)

class ResourceNotFoundException(ResourceException):
    def __init__(self, message="Resource not found", code="RESOURCE_NOT_FOUND"):
        super().__init__(message, code)

class ResourceConflictException(ResourceException):
    def __init__(self, message="Resource conflict", code="RESOURCE_CONFLICT"):
        super().__init__(message, code)

class BusinessRuleException(EVotingException):
    def __init__(self, message="Business rule violation", code="BUSINESS_RULE_VIOLATION"):
        super().__init__(message, code)

class VoterAlreadyVotedException(BusinessRuleException):
    def __init__(self, message="Voter has already voted in this election", code="VOTER_ALREADY_VOTED"):
        super().__init__(message, code)

class PollNotOpenException(BusinessRuleException):
    def __init__(self, message="Poll is not currently open", code="POLL_NOT_OPEN"):
        super().__init__(message, code)

class InvalidElectionStateException(BusinessRuleException):
    def __init__(self, message="Invalid election state for this operation", code="INVALID_ELECTION_STATE"):
        super().__init__(message, code)

class DatabaseException(EVotingException):
    def __init__(self, message="Database error", code="DATABASE_ERROR"):
        super().__init__(message, code)

class DatabaseUnavailableException(DatabaseException):
    def __init__(self, message="Database is currently unavailable", code="DATABASE_UNAVAILABLE"):
        super().__init__(message, code)

class TransactionFailedException(DatabaseException):
    def __init__(self, message="Database transaction failed", code="TRANSACTION_FAILED"):
        super().__init__(message, code)
