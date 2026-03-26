import time
import uuid
from django.utils.deprecation import MiddlewareMixin
from .logging_config import get_logger

class RequestLoggingMiddleware(MiddlewareMixin):
    def process_request(self, request):
        request.start_time = time.time()
        # Generate correlation ID if not present
        correlation_id = request.headers.get('X-Correlation-ID', str(uuid.uuid4()))
        request.correlation_id = correlation_id
        
        logger = get_logger('info')
        ip = self.get_client_ip(request)
        user = request.user.username if hasattr(request, 'user') and request.user.is_authenticated else 'Anonymous'
        logger.info(f"[{correlation_id}] Incoming request: {request.method} {request.path} from {ip} by {user}")

    def process_response(self, request, response):
        duration = time.time() - getattr(request, 'start_time', time.time())
        correlation_id = getattr(request, 'correlation_id', 'unknown')
        
        logger = get_logger('info')
        logger.info(f"[{correlation_id}] Completed request: {request.method} {request.path} with status {response.status_code} in {duration:.4f}s")
        
        # Add correlation ID to response headers
        response['X-Correlation-ID'] = correlation_id
        return response

    def process_exception(self, request, exception):
        correlation_id = getattr(request, 'correlation_id', 'unknown')
        logger = get_logger('errors')
        logger.error(f"[{correlation_id}] Unhandled exception during request: {request.method} {request.path}: {exception}", exc_info=True)
        return None

    def get_client_ip(self, request):
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            ip = x_forwarded_for.split(',')[0]
        else:
            ip = request.META.get('REMOTE_ADDR')
        return ip
