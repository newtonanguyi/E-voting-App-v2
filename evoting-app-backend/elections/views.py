from rest_framework import generics, status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.permissions import IsAdminOrReadOnlyVoter, IsAdminUser
from elections.models import Candidate, Poll, Position, VotingStation
from elections.serializers import (
    AssignCandidatesSerializer,
    CandidateCreateSerializer,
    CandidateSerializer,
    CandidateUpdateSerializer,
    PollCreateSerializer,
    PollSerializer,
    PollUpdateSerializer,
    PositionCreateSerializer,
    PositionSerializer,
    VotingStationCreateSerializer,
    VotingStationSerializer,
)
from elections.services import (
    CandidateService,
    PollService,
    PositionService,
    VotingStationService,
)

from core.logging_config import get_logger

logger = get_logger('info')


class CandidateListCreateView(generics.ListCreateAPIView):
    permission_classes = [IsAdminOrReadOnlyVoter]

    def get_queryset(self):
        service = CandidateService()
        return service.search(self.request.query_params)

    def get_serializer_class(self):
        if self.request.method == "POST":
            return CandidateCreateSerializer
        return CandidateSerializer

    def perform_create(self, serializer):
        service = CandidateService()
        correlation_id = getattr(self.request, 'correlation_id', 'unknown')
        try:
            service.create(serializer.validated_data, self.request.user)
        except Exception as exc:
            logger.error(f"[{correlation_id}] Error creating candidate: {exc}", exc_info=True)
            raise


class CandidateDetailView(generics.RetrieveUpdateAPIView):
    permission_classes = [IsAdminOrReadOnlyVoter]
    queryset = Candidate.objects.all()

    def get_serializer_class(self):
        if self.request.method in ("PUT", "PATCH"):
            return CandidateUpdateSerializer
        return CandidateSerializer

    def perform_update(self, serializer):
        service = CandidateService()
        correlation_id = getattr(self.request, 'correlation_id', 'unknown')
        try:
            service.update(self.get_object(), serializer.validated_data, self.request.user)
        except Exception as exc:
            logger.error(f"[{correlation_id}] Error updating candidate: {exc}", exc_info=True)
            raise


class CandidateDeactivateView(APIView):
    permission_classes = [IsAdminUser]

    def post(self, request, pk):
        correlation_id = getattr(request, 'correlation_id', 'unknown')
        service = CandidateService()
        try:
            service.deactivate(pk, request.user)
            return Response({"detail": "Candidate deactivated."})
        except Exception as exc:
            logger.error(f"[{correlation_id}] Error deactivating candidate {pk}: {exc}", exc_info=True)
            raise


class VotingStationListCreateView(generics.ListCreateAPIView):
    permission_classes = [IsAdminOrReadOnlyVoter]
    queryset = VotingStation.objects.all()

    def get_serializer_class(self):
        if self.request.method == "POST":
            return VotingStationCreateSerializer
        return VotingStationSerializer

    def perform_create(self, serializer):
        service = VotingStationService()
        correlation_id = getattr(self.request, 'correlation_id', 'unknown')
        try:
            service.create(serializer.validated_data, self.request.user)
        except Exception as exc:
            logger.error(f"[{correlation_id}] Error creating voting station: {exc}", exc_info=True)
            raise


class VotingStationDetailView(generics.RetrieveUpdateAPIView):
    permission_classes = [IsAdminOrReadOnlyVoter]
    queryset = VotingStation.objects.all()
    serializer_class = VotingStationSerializer

    def perform_update(self, serializer):
        service = VotingStationService()
        correlation_id = getattr(self.request, 'correlation_id', 'unknown')
        try:
            service.update(self.get_object(), serializer.validated_data, self.request.user)
        except Exception as exc:
            logger.error(f"[{correlation_id}] Error updating voting station: {exc}", exc_info=True)
            raise


class VotingStationDeactivateView(APIView):
    permission_classes = [IsAdminUser]

    def post(self, request, pk):
        correlation_id = getattr(request, 'correlation_id', 'unknown')
        service = VotingStationService()
        try:
            service.deactivate(pk, request.user)
            return Response({"detail": "Station deactivated."})
        except Exception as exc:
            logger.error(f"[{correlation_id}] Error deactivating station {pk}: {exc}", exc_info=True)
            raise


class PositionListCreateView(generics.ListCreateAPIView):
    permission_classes = [IsAdminOrReadOnlyVoter]
    queryset = Position.objects.all()

    def get_serializer_class(self):
        if self.request.method == "POST":
            return PositionCreateSerializer
        return PositionSerializer

    def perform_create(self, serializer):
        service = PositionService()
        correlation_id = getattr(self.request, 'correlation_id', 'unknown')
        try:
            service.create(serializer.validated_data, self.request.user)
        except Exception as exc:
            logger.error(f"[{correlation_id}] Error creating position: {exc}", exc_info=True)
            raise


class PositionDetailView(generics.RetrieveUpdateAPIView):
    permission_classes = [IsAdminOrReadOnlyVoter]
    queryset = Position.objects.all()

    def get_serializer_class(self):
        if self.request.method in ("PUT", "PATCH"):
            return PositionCreateSerializer
        return PositionSerializer

    def perform_update(self, serializer):
        service = PositionService()
        correlation_id = getattr(self.request, 'correlation_id', 'unknown')
        try:
            service.update(self.get_object(), serializer.validated_data, self.request.user)
        except Exception as exc:
            logger.error(f"[{correlation_id}] Error updating position: {exc}", exc_info=True)
            raise


class PositionDeactivateView(APIView):
    permission_classes = [IsAdminUser]

    def post(self, request, pk):
        correlation_id = getattr(request, 'correlation_id', 'unknown')
        service = PositionService()
        try:
            service.deactivate(pk, request.user)
            return Response({"detail": "Position deactivated."})
        except Exception as exc:
            logger.error(f"[{correlation_id}] Error deactivating position {pk}: {exc}", exc_info=True)
            raise


class PollListCreateView(generics.ListCreateAPIView):
    permission_classes = [IsAdminOrReadOnlyVoter]
    queryset = Poll.objects.all()
    serializer_class = PollSerializer

    def create(self, request, *args, **kwargs):
        correlation_id = getattr(request, 'correlation_id', 'unknown')
        try:
            serializer = PollCreateSerializer(data=request.data)
            serializer.is_valid(raise_exception=True)
            service = PollService()
            poll = service.create(serializer.validated_data, request.user)
            return Response(
                PollSerializer(poll).data,
                status=status.HTTP_201_CREATED,
            )
        except Exception as exc:
            logger.error(f"[{correlation_id}] Error creating poll: {exc}", exc_info=True)
            raise


class PollDetailView(generics.RetrieveAPIView):
    permission_classes = [IsAdminOrReadOnlyVoter]
    queryset = Poll.objects.prefetch_related(
        "poll_positions__position",
        "poll_positions__candidates",
        "stations",
    ).all()
    serializer_class = PollSerializer


class PollUpdateView(APIView):
    permission_classes = [IsAdminUser]

    def patch(self, request, pk):
        correlation_id = getattr(request, 'correlation_id', 'unknown')
        try:
            poll = Poll.objects.get(pk=pk)
        except Poll.DoesNotExist:
            return Response({"detail": "Poll not found."}, status=status.HTTP_404_NOT_FOUND)

        try:
            serializer = PollUpdateSerializer(poll, data=request.data, partial=True)
            serializer.is_valid(raise_exception=True)

            service = PollService()
            service.update(poll, serializer.validated_data, request.user)
            return Response(PollSerializer(poll).data)
        except Exception as exc:
            logger.error(f"[{correlation_id}] Error updating poll {pk}: {exc}", exc_info=True)
            raise


class PollDeleteView(APIView):
    permission_classes = [IsAdminUser]

    def delete(self, request, pk):
        correlation_id = getattr(request, 'correlation_id', 'unknown')
        service = PollService()
        try:
            service.delete(pk, request.user)
            return Response(status=status.HTTP_204_NO_CONTENT)
        except Exception as exc:
            logger.error(f"[{correlation_id}] Error deleting poll {pk}: {exc}", exc_info=True)
            raise


class PollToggleStatusView(APIView):
    permission_classes = [IsAdminUser]

    def post(self, request, pk):
        correlation_id = getattr(request, 'correlation_id', 'unknown')
        action = request.data.get("action")
        if action not in ("open", "close"):
            return Response(
                {"detail": "Action must be 'open' or 'close'."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        service = PollService()
        try:
            poll = service.toggle_status(pk, action, request.user)
            return Response(PollSerializer(poll).data)
        except Exception as exc:
            logger.error(f"[{correlation_id}] Error toggling poll status {pk}: {exc}", exc_info=True)
            raise


class AssignCandidatesView(APIView):
    permission_classes = [IsAdminUser]
    serializer_class = AssignCandidatesSerializer

    def post(self, request):
        correlation_id = getattr(request, 'correlation_id', 'unknown')
        try:
            serializer = AssignCandidatesSerializer(data=request.data)
            serializer.is_valid(raise_exception=True)
            service = PollService()
            poll_position = service.assign_candidates(
                serializer.validated_data["poll_position_id"],
                serializer.validated_data["candidate_ids"],
                request.user,
            )
            return Response({
                "detail": f"Candidates assigned to {poll_position.position.title}.",
                "candidate_count": poll_position.candidates.count(),
            })
        except Exception as exc:
            logger.error(f"[{correlation_id}] Error assigning candidates: {exc}", exc_info=True)
            raise