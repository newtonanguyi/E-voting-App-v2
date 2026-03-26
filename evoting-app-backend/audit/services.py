from audit.models import AuditLog
from core.decorators import log_method_execution, handle_exceptions, log_database_operation
from core.logging_config import get_logger

logger = get_logger('audit')

class AuditService:
    @staticmethod
    @log_database_operation()
    @handle_exceptions()
    def log(action, user_identifier, details=""):
        logger.info(f"Audit log created: {action} by {user_identifier}")
        return AuditLog.objects.create(
            action=action,
            user_identifier=user_identifier,
            details=details,
        )

    @staticmethod
    @log_method_execution('audit')
    @handle_exceptions('errors')
    def get_recent(limit=20):
        return AuditLog.objects.all()[:limit]

    @staticmethod
    @log_method_execution('audit')
    @handle_exceptions('errors')
    def filter_by_action(action_type):
        return AuditLog.objects.filter(action=action_type)

    @staticmethod
    @log_method_execution('audit')
    @handle_exceptions('errors')
    def filter_by_user(user_identifier):
        return AuditLog.objects.filter(user_identifier__icontains=user_identifier)

    @staticmethod
    @log_method_execution('audit')
    @handle_exceptions('errors')
    def get_action_types():
        return (
            AuditLog.objects.values_list("action", flat=True)
            .distinct()
            .order_by("action")
        )
