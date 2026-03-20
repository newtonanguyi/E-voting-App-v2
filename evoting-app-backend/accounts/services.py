from django.contrib.auth import get_user_model
from django.db import transaction

from accounts.models import VoterProfile
from audit.services import AuditService
from elections.models import VotingStation

from core.exceptions import (
    EVotingException, ValidationException, ResourceNotFoundException,
    InvalidStateException, DatabaseException, InvalidCredentialsException,
    AccountDeactivatedException, AccountNotVerifiedException
)
from core.logging_config import get_logger
from core.decorators import log_method_execution

User = get_user_model()


class AuthenticationService:
    def __init__(self):
        self._audit = AuditService()
        self.logger = get_logger('security')

    @log_method_execution('security')
    def authenticate_admin(self, username, password):
        self.logger.debug(f"Admin login attempt for username: {username}")
        if not username or not password:
            raise ValidationException("Username and password are required")
            
        try:
            user = User.objects.get(username=username)
        except User.DoesNotExist:
            self.logger.warning(f"Admin login failed: User not found ({username})")
            self._audit.log("LOGIN_FAILED", username, "Invalid admin credentials")
            raise InvalidCredentialsException()

        if not user.check_password(password):
            self.logger.warning(f"Admin login failed: Wrong password ({username})")
            self._audit.log("LOGIN_FAILED", username, "Wrong password")
            raise InvalidCredentialsException()

        if not user.is_admin_user:
            self.logger.warning(f"Admin login failed: Not an admin ({username})")
            self._audit.log("LOGIN_FAILED", username, "Not an admin account")
            raise InvalidCredentialsException("This is not an admin account.")

        if not user.is_active:
            self.logger.warning(f"Admin login failed: Account deactivated ({username})")
            self._audit.log("LOGIN_FAILED", username, "Account deactivated")
            raise AccountDeactivatedException()

        self.logger.info(f"Admin login successful for {username}")
        self._audit.log("LOGIN", username, "Admin login successful")
        return user, None

    @log_method_execution('security')
    def authenticate_voter(self, voter_card_number, password):
        self.logger.debug(f"Voter login attempt for card: {voter_card_number}")
        if not voter_card_number or not password:
            raise ValidationException("Voter card number and password are required")
            
        try:
            profile = VoterProfile.objects.select_related("user").get(
                voter_card_number=voter_card_number
            )
        except VoterProfile.DoesNotExist:
            self.logger.warning(f"Voter login failed: Profile not found ({voter_card_number})")
            self._audit.log("LOGIN_FAILED", voter_card_number, "Invalid voter credentials")
            raise InvalidCredentialsException("Invalid voter card number or password.")

        user = profile.user

        if not user.check_password(password):
            self.logger.warning(f"Voter login failed: Wrong password ({voter_card_number})")
            self._audit.log("LOGIN_FAILED", voter_card_number, "Invalid voter credentials")
            raise InvalidCredentialsException("Invalid voter card number or password.")

        if not user.is_active:
            self.logger.warning(f"Voter login failed: Account deactivated ({voter_card_number})")
            self._audit.log("LOGIN_FAILED", voter_card_number, "Voter account deactivated")
            raise AccountDeactivatedException("This voter account has been deactivated.")

        if not user.is_verified:
            self.logger.warning(f"Voter login failed: Account not verified ({voter_card_number})")
            self._audit.log("LOGIN_FAILED", voter_card_number, "Voter not verified")
            raise AccountNotVerifiedException("Your registration has not been verified yet.")

        self.logger.info(f"Voter login successful for {voter_card_number}")
        self._audit.log("LOGIN", voter_card_number, "Voter login successful")
        return user, None


class VoterRegistrationService:
    def __init__(self):
        self._audit = AuditService()
        self.logger = get_logger('info')

    @log_method_execution('info')
    @transaction.atomic
    def register(self, validated_data):
        self.logger.debug(f"Registering new voter with email: {validated_data.get('email')}")
        
        try:
            names = validated_data["full_name"].split(" ", 1)
            try:
                station = VotingStation.objects.get(pk=validated_data["station_id"])
            except VotingStation.DoesNotExist:
                raise ResourceNotFoundException(f"Station with ID {validated_data['station_id']} not found")

            user = User.objects.create_user(
                username=validated_data["email"],
                email=validated_data["email"],
                password=validated_data["password"],
                first_name=names[0],
                last_name=names[1] if len(names) > 1 else "",
                role=User.Role.VOTER,
                is_verified=False,
            )

            profile = VoterProfile.objects.create(
                user=user,
                national_id=validated_data["national_id"],
                date_of_birth=validated_data["date_of_birth"],
                gender=validated_data["gender"],
                address=validated_data["address"],
                phone=validated_data["phone"],
                station=station,
            )

            self.logger.info(f"Voter registered successfully: {profile.voter_card_number}")
            self._audit.log(
                "REGISTER",
                validated_data["full_name"],
                f"New voter registered with card: {profile.voter_card_number}",
            )
            return profile
        except EVotingException:
            raise
        except Exception as e:
            self.logger.error(f"Failed to register voter: {e}", exc_info=True)
            raise DatabaseException(f"Error registering voter: {str(e)}") from e


class AdminManagementService:
    def __init__(self):
        self._audit = AuditService()
        self.logger = get_logger('info')

    @log_method_execution('info')
    @transaction.atomic
    def create_admin(self, validated_data, created_by):
        self.logger.debug(f"Creating new admin user: {validated_data.get('username')}")
        try:
            names = validated_data["full_name"].split(" ", 1)
            user = User.objects.create_user(
                username=validated_data["username"],
                email=validated_data["email"],
                password=validated_data["password"],
                first_name=names[0],
                last_name=names[1] if len(names) > 1 else "",
                role=validated_data["role"],
                is_verified=True,
                is_staff=True,
            )
            self.logger.info(f"Admin created successfully: {user.username}")
            self._audit.log(
                "CREATE_ADMIN",
                created_by.username,
                f"Created admin: {user.username} (Role: {user.role})",
            )
            return user
        except Exception as e:
            self.logger.error(f"Failed to create admin: {e}", exc_info=True)
            raise DatabaseException(f"Error creating admin: {str(e)}") from e

    @log_method_execution('info')
    def deactivate(self, admin_id, deactivated_by):
        self.logger.debug(f"Deactivating admin ID: {admin_id}")
        try:
            admin_user = User.objects.get(pk=admin_id)
        except User.DoesNotExist:
            raise ResourceNotFoundException(f"Admin with ID {admin_id} not found")

        admin_user.is_active = False
        admin_user.save()
        self.logger.info(f"Admin deactivated: {admin_user.username}")
        self._audit.log(
            "DEACTIVATE_ADMIN",
            deactivated_by.username,
            f"Deactivated admin: {admin_user.username}",
        )
        return admin_user


class VoterManagementService:
    def __init__(self):
        self._audit = AuditService()
        self.logger = get_logger('info')

    @log_method_execution('info')
    def verify(self, voter_id: int, verified_by: User) -> User:
        """Verify a voter account with full error handling and logging."""
        try:
            self.logger.debug(f"Verifying voter: {voter_id} by {verified_by.username}")
            
            # Validate input
            if not isinstance(voter_id, int) or voter_id <= 0:
                self.logger.warning(f"Invalid voter_id type/value: {voter_id}")
                raise ValidationException("Invalid voter ID")
            
            # Check existence
            try:
                user = User.objects.get(pk=voter_id, role=User.Role.VOTER)
            except User.DoesNotExist:
                self.logger.warning(f"Voter not found: {voter_id}")
                raise ResourceNotFoundException(f"Voter {voter_id} not found")
            
            # Business rule check
            if user.is_verified:
                self.logger.info(f"Voter already verified: {voter_id}")
                raise InvalidStateException("Voter is already verified")
            
            # Update
            user.is_verified = True
            user.save(update_fields=["is_verified"])
            
            self.logger.info(f"Voter {voter_id} verified successfully")
            self._audit.log("VERIFY_VOTER", verified_by.username, 
                           f"Verified voter: {user.get_full_name()}")
            
            return user
            
        except EVotingException:
            raise  # Re-raise custom exceptions
        except Exception as exc:
            self.logger.error(f"Unexpected error verifying voter {voter_id}: {exc}", 
                        exc_info=True)
            raise DatabaseException("Failed to verify voter") from exc

    @log_method_execution('info')
    def verify_all_pending(self, verified_by):
        self.logger.debug(f"Verifying all pending voters by {verified_by.username}")
        try:
            unverified = User.objects.filter(role=User.Role.VOTER, is_verified=False)
            count = unverified.update(is_verified=True)
            self.logger.info(f"Verified {count} pending voters")
            self._audit.log(
                "VERIFY_ALL_VOTERS",
                verified_by.username,
                f"Verified {count} voters",
            )
            return count
        except Exception as e:
            self.logger.error(f"Unexpected error verifying all pending: {e}", exc_info=True)
            raise DatabaseException("Failed to verify all pending voters") from e

    @log_method_execution('info')
    def deactivate(self, voter_id, deactivated_by):
        self.logger.debug(f"Deactivating voter ID: {voter_id}")
        try:
            user = User.objects.get(pk=voter_id, role=User.Role.VOTER)
        except User.DoesNotExist:
            raise ResourceNotFoundException(f"Voter with ID {voter_id} not found")

        user.is_active = False
        user.save(update_fields=["is_active"])
        self.logger.info(f"Voter deactivated: {voter_id}")
        self._audit.log(
            "DEACTIVATE_VOTER",
            deactivated_by.username,
            f"Deactivated voter: {user.get_full_name()}",
        )
        return user

    @log_method_execution('info')
    def search(self, query_params):
        qs = User.objects.filter(role=User.Role.VOTER).select_related("voter_profile")

        if name := query_params.get("name"):
            qs = qs.filter(first_name__icontains=name) | qs.filter(last_name__icontains=name)
        if card := query_params.get("card"):
            qs = qs.filter(voter_profile__voter_card_number=card)
        if nid := query_params.get("national_id"):
            qs = qs.filter(voter_profile__national_id=nid)
        if station_id := query_params.get("station_id"):
            qs = qs.filter(voter_profile__station_id=station_id)

        return qs