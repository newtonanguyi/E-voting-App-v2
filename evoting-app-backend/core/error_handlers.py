from rest_framework.views import exception_handler
from .exceptions import EVotingException
from .response_formatter import format_error_response

def custom_exception_handler(exc, context):
    """
    Custom exception handler for Django REST Framework that integrates
    with our EVotingException hierarchy.
    """
    # Call REST framework's default exception handler first
    response = exception_handler(exc, context)

    # Get correlation ID from request if available
    correlation_id = None
    if context and 'request' in context:
        correlation_id = getattr(context['request'], 'correlation_id', None)

    if isinstance(exc, EVotingException):
        status_code = 400
        if "AuthenticationException" in [c.__name__ for c in exc.__class__.__mro__]:
            status_code = 401
        elif "AuthorizationException" in [c.__name__ for c in exc.__class__.__mro__]:
            status_code = 403
        elif "ResourceNotFoundException" in [c.__name__ for c in exc.__class__.__mro__]:
            status_code = 404
        elif "ResourceConflictException" in [c.__name__ for c in exc.__class__.__mro__]:
            status_code = 409
            
        return format_error_response(
            code=exc.code,
            message=exc.message,
            correlation_id=correlation_id,
            status=status_code
        )

    if response is not None:
        return format_error_response(
            code="VALIDATION_ERROR" if response.status_code == 400 else "ERROR",
            message="An error occurred",
            details=response.data,
            correlation_id=correlation_id,
            status=response.status_code
        )

    return format_error_response(
        code="INTERNAL_SERVER_ERROR",
        message="An unexpected error occurred",
        correlation_id=correlation_id,
        status=500
    )
