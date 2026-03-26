from rest_framework.response import Response
from django.utils import timezone

def format_success_response(data=None, message="Success", code="SUCCESS", status=200):
    """Standardized format for successful API responses."""
    response_data = {
        "success": True,
        "message": message,
        "code": code,
        "data": data or {}
    }
    return Response(response_data, status=status)

def format_error_response(code, message, details=None, correlation_id=None, status=400):
    """Standardized format for error API responses."""
    response_data = {
        "success": False,
        "error": {
            "code": code,
            "message": message,
            "details": details or {},
            "correlation_id": correlation_id,
            "timestamp": timezone.now().isoformat()
        }
    }
    return Response(response_data, status=status)
