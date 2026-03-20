from rest_framework import generics
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.permissions import IsAdminUser
from audit.serializers import AuditLogSerializer
from audit.services import AuditService
from core.logging_config import get_logger

logger = get_logger('audit')


class AuditLogListView(generics.ListAPIView):
    permission_classes = [IsAdminUser]
    serializer_class = AuditLogSerializer

    def get_queryset(self):
        try:
            qs = AuditService.get_recent(limit=None)

            if action := self.request.query_params.get("action"):
                qs = qs.filter(action=action)
            if user := self.request.query_params.get("user"):
                qs = qs.filter(user_identifier__icontains=user)

            return qs
        except Exception as exc:
            correlation_id = getattr(self.request, 'correlation_id', 'unknown')
            logger.error(f"[{correlation_id}] Error fetching audit logs: {exc}", exc_info=True)
            raise


class AuditActionTypesView(APIView):
    permission_classes = [IsAdminUser]

    def get(self, request):
        correlation_id = getattr(request, 'correlation_id', 'unknown')
        try:
            types = list(AuditService.get_action_types())
            return Response(types)
        except Exception as exc:
            logger.error(f"[{correlation_id}] Error fetching audit action types: {exc}", exc_info=True)
            raise
