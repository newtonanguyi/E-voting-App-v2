from django.contrib.auth import get_user_model
from rest_framework import generics, status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken

from accounts.permissions import IsAdminUser, IsSuperAdmin
from accounts.serializers import (
    AdminCreateSerializer,
    AdminListSerializer,
    AdminLoginSerializer,
    ChangePasswordSerializer,
    UserSerializer,
    VoterListSerializer,
    VoterLoginSerializer,
    VoterProfileSerializer,
    VoterRegistrationSerializer,
)
from accounts.services import (
    AdminManagementService,
    AuthenticationService,
    VoterManagementService,
    VoterRegistrationService,
)

from core.logging_config import get_logger
from core.exceptions import EVotingException, ValidationException, InvalidCredentialsException

User = get_user_model()
logger = get_logger('info')


class AdminLoginView(APIView):
    permission_classes = [AllowAny]
    serializer_class = AdminLoginSerializer

    def post(self, request):
        correlation_id = getattr(request, 'correlation_id', 'unknown')
        logger.info(f"[{correlation_id}] Admin login attempt: {request.data.get('username')}")
        
        try:
            serializer = self.serializer_class(data=request.data)
            if not serializer.is_valid():
                logger.warning(f"[{correlation_id}] Validation failed: {serializer.errors}")
                return Response({
                    "success": False,
                    "error": {"code": "VALIDATION_ERROR", "details": serializer.errors}
                }, status=status.HTTP_400_BAD_REQUEST)

            service = AuthenticationService()
            user, error = service.authenticate_admin(
                serializer.validated_data["username"],
                serializer.validated_data["password"],
            )

            if error:
                logger.warning(f"[{correlation_id}] Admin login failed: {error}")
                return Response({"detail": error}, status=status.HTTP_401_UNAUTHORIZED)

            refresh = RefreshToken.for_user(user)
            logger.info(f"[{correlation_id}] Admin login successful: {user.username}")
            
            return Response({
                "access": str(refresh.access_token),
                "refresh": str(refresh),
                "user": {
                    "id": user.id,
                    "username": user.username,
                    "full_name": user.get_full_name(),
                    "role": user.role,
                },
            })
        except EVotingException as exc:
            logger.warning(f"[{correlation_id}] Auth exception: {exc}")
            raise
        except Exception as exc:
            logger.error(f"[{correlation_id}] Unexpected error in admin login: {exc}", exc_info=True)
            raise


class VoterLoginView(APIView):
    permission_classes = [AllowAny]
    serializer_class = VoterLoginSerializer

    def post(self, request):
        correlation_id = getattr(request, 'correlation_id', 'unknown')
        logger.info(f"[{correlation_id}] Voter login attempt")
        
        try:
            serializer = self.serializer_class(data=request.data)
            if not serializer.is_valid():
                logger.warning(f"[{correlation_id}] Validation failed: {serializer.errors}")
                return Response({
                    "success": False,
                    "error": {"code": "VALIDATION_ERROR", "details": serializer.errors}
                }, status=status.HTTP_400_BAD_REQUEST)

            service = AuthenticationService()
            user, error = service.authenticate_voter(
                serializer.validated_data["voter_card_number"],
                serializer.validated_data["password"],
            )

            if error:
                logger.warning(f"[{correlation_id}] Voter login failed: {error}")
                return Response({"detail": error}, status=status.HTTP_401_UNAUTHORIZED)

            refresh = RefreshToken.for_user(user)
            logger.info(f"[{correlation_id}] Voter login successful")
            
            return Response({
                "access": str(refresh.access_token),
                "refresh": str(refresh),
                "user": {
                    "id": user.id,
                    "full_name": user.get_full_name(),
                    "voter_card_number": user.voter_profile.voter_card_number,
                    "role": user.role,
                },
            })
        except Exception as exc:
            logger.error(f"[{correlation_id}] Unexpected error in voter login: {exc}", exc_info=True)
            raise


class VoterRegistrationView(APIView):
    permission_classes = [AllowAny]
    serializer_class = VoterRegistrationSerializer

    def post(self, request):
        correlation_id = getattr(request, 'correlation_id', 'unknown')
        logger.info(f"[{correlation_id}] Registration attempt")
        
        try:
            serializer = self.serializer_class(data=request.data)
            if not serializer.is_valid():
                logger.warning(f"[{correlation_id}] Registration validation failed: {serializer.errors}")
                return Response({
                    "success": False,
                    "error": {"code": "VALIDATION_ERROR", "details": serializer.errors}
                }, status=status.HTTP_400_BAD_REQUEST)

            service = VoterRegistrationService()
            profile = service.register(serializer.validated_data)

            logger.info(f"[{correlation_id}] Registration successful for card: {profile.voter_card_number}")
            return Response(
                {
                    "detail": "Registration successful. Pending admin verification.",
                    "voter_card_number": profile.voter_card_number,
                },
                status=status.HTTP_201_CREATED,
            )
        except Exception as exc:
            logger.error(f"[{correlation_id}] Unexpected error in registration: {exc}", exc_info=True)
            raise


class VoterProfileView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        correlation_id = getattr(request, 'correlation_id', 'unknown')
        try:
            serializer = VoterProfileSerializer(request.user.voter_profile)
            return Response(serializer.data)
        except Exception as exc:
            logger.error(f"[{correlation_id}] Error returning voter profile: {exc}", exc_info=True)
            raise


class ChangePasswordView(APIView):
    permission_classes = [IsAuthenticated]
    serializer_class = ChangePasswordSerializer

    def post(self, request):
        correlation_id = getattr(request, 'correlation_id', 'unknown')
        logger.info(f"[{correlation_id}] Change password attempt")
        
        try:
            serializer = self.serializer_class(data=request.data)
            if not serializer.is_valid():
                logger.warning(f"[{correlation_id}] Change password validation failed")
                return Response({
                    "success": False,
                    "error": {"code": "VALIDATION_ERROR", "details": serializer.errors}
                }, status=status.HTTP_400_BAD_REQUEST)

            if not request.user.check_password(serializer.validated_data["current_password"]):
                logger.warning(f"[{correlation_id}] Incorrect current password")
                return Response(
                    {"detail": "Incorrect current password."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            request.user.set_password(serializer.validated_data["new_password"])
            request.user.save()

            logger.info(f"[{correlation_id}] Password changed successfully")
            return Response({"detail": "Password changed successfully."})
        except Exception as exc:
            logger.error(f"[{correlation_id}] Error in password change: {exc}", exc_info=True)
            raise


class VoterListView(generics.ListAPIView):
    permission_classes = [IsAdminUser]
    serializer_class = VoterListSerializer

    def get_queryset(self):
        service = VoterManagementService()
        return service.search(self.request.query_params)


class VoterVerifyView(APIView):
    permission_classes = [IsAdminUser]

    def post(self, request, pk):
        correlation_id = getattr(request, 'correlation_id', 'unknown')
        try:
            service = VoterManagementService()
            service.verify(pk, request.user)
            return Response({"detail": "Voter verified successfully."})
        except Exception as exc:
            logger.error(f"[{correlation_id}] Verify voter error: {exc}", exc_info=True)
            raise


class VoterVerifyAllView(APIView):
    permission_classes = [IsAdminUser]

    def post(self, request):
        correlation_id = getattr(request, 'correlation_id', 'unknown')
        try:
            service = VoterManagementService()
            count = service.verify_all_pending(request.user)
            return Response({"detail": f"{count} voters verified."})
        except Exception as exc:
            logger.error(f"[{correlation_id}] Verify all pending voters error: {exc}", exc_info=True)
            raise


class VoterDeactivateView(APIView):
    permission_classes = [IsAdminUser]

    def post(self, request, pk):
        correlation_id = getattr(request, 'correlation_id', 'unknown')
        try:
            service = VoterManagementService()
            service.deactivate(pk, request.user)
            return Response({"detail": "Voter deactivated."})
        except Exception as exc:
            logger.error(f"[{correlation_id}] Deactivate voter error: {exc}", exc_info=True)
            raise


class AdminListView(generics.ListAPIView):
    permission_classes = [IsAdminUser]
    serializer_class = AdminListSerializer

    def get_queryset(self):
        return User.objects.filter(role__in=User.ADMIN_ROLES).order_by("-date_joined")


class AdminCreateView(APIView):
    permission_classes = [IsSuperAdmin]
    serializer_class = AdminCreateSerializer

    def post(self, request):
        correlation_id = getattr(request, 'correlation_id', 'unknown')
        logger.info(f"[{correlation_id}] Admin creation attempt")
        
        try:
            serializer = self.serializer_class(data=request.data)
            if not serializer.is_valid():
                logger.warning(f"[{correlation_id}] Admin validation failed: {serializer.errors}")
                return Response({
                    "success": False,
                    "error": {"code": "VALIDATION_ERROR", "details": serializer.errors}
                }, status=status.HTTP_400_BAD_REQUEST)

            service = AdminManagementService()
            admin_user = service.create_admin(serializer.validated_data, request.user)

            logger.info(f"[{correlation_id}] Admin created: {admin_user.username}")
            return Response(
                {
                    "detail": f"Admin '{admin_user.username}' created with role: {admin_user.role}",
                    "id": admin_user.id,
                },
                status=status.HTTP_201_CREATED,
            )
        except Exception as exc:
            logger.error(f"[{correlation_id}] Error creating admin: {exc}", exc_info=True)
            raise


class AdminDeactivateView(APIView):
    permission_classes = [IsSuperAdmin]

    def post(self, request, pk):
        correlation_id = getattr(request, 'correlation_id', 'unknown')
        if pk == request.user.pk:
            return Response(
                {"detail": "Cannot deactivate your own account."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        try:
            service = AdminManagementService()
            service.deactivate(pk, request.user)
            return Response({"detail": "Admin deactivated."})
        except Exception as exc:
            logger.error(f"[{correlation_id}] Error deactivating admin: {exc}", exc_info=True)
            raise