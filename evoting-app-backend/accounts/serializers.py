from datetime import date, datetime

from django.conf import settings
from django.contrib.auth import get_user_model
from rest_framework import serializers

from accounts.models import VoterProfile
from elections.models import VotingStation
from core.logging_config import get_logger

User = get_user_model()
logger = get_logger('info')


class UserSerializer(serializers.ModelSerializer):
    full_name = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = [
            "id", "username", "email", "first_name", "last_name",
            "full_name", "role", "is_active", "is_verified", "date_joined",
            "password",
        ]
        read_only_fields = ["id", "date_joined"]

    def get_full_name(self, obj):
        return obj.first_name + " " + obj.last_name


class VoterProfileSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)
    age = serializers.ReadOnlyField()
    station_name = serializers.CharField(source="station.name", read_only=True, default=None)

    class Meta:
        model = VoterProfile
        fields = [
            "id", "user", "national_id", "voter_card_number", "date_of_birth",
            "age", "gender", "address", "phone", "station", "station_name",
        ]
        read_only_fields = ["id"]


class AdminLoginSerializer(serializers.Serializer):
    username = serializers.CharField()
    password = serializers.CharField()


class VoterLoginSerializer(serializers.Serializer):
    voter_card_number = serializers.CharField(max_length=12)
    password = serializers.CharField()


class VoterRegistrationSerializer(serializers.Serializer):
    full_name = serializers.CharField(max_length=200)
    national_id = serializers.CharField(max_length=50)
    date_of_birth = serializers.DateField()
    gender = serializers.ChoiceField(choices=VoterProfile.Gender.choices)
    address = serializers.CharField()
    phone = serializers.CharField(max_length=20)
    email = serializers.EmailField()
    station_id = serializers.IntegerField()
    password = serializers.CharField(min_length=6, write_only=True)
    confirm_password = serializers.CharField(min_length=6, write_only=True)

    def validate_national_id(self, value: str) -> str:
        """
        Validate national ID is not already registered.
        """
        try:
            if not value or len(value) < 5:
                logger.debug(f"Invalid national ID format: {value}")
                raise serializers.ValidationError(
                    {
                        "code": "INVALID_FORMAT",
                        "message": "National ID must be at least 5 characters"
                    }
                )
            
            if VoterProfile.objects.filter(national_id=value).exists():
                logger.warning(f"Duplicate national ID registration attempt: {value}")
                raise serializers.ValidationError(
                    {
                        "code": "DUPLICATE_RECORD",
                        "message": "A voter with this National ID already exists"
                    }
                )
            
            logger.debug(f"National ID validation passed: {value[:5]}***")
            return value
            
        except serializers.ValidationError:
            raise
        except Exception as exc:
            logger.error(f"Unexpected error validating national ID: {exc}", exc_info=True)
            raise serializers.ValidationError(
                {
                    "code": "VALIDATION_ERROR",
                    "message": "Failed to validate National ID"
                }
            )

    def validate_date_of_birth(self, value):
        """Validate age is at least 18."""
        try:
            today = date.today()
            age = today.year - value.year
            if age < 18:
                logger.warning(f"Underage registration attempt. Age: {age}")
                raise serializers.ValidationError({
                    "code": "UNDERAGE",
                    "message": "You must be at least 18 years old."
                })
            return value
        except serializers.ValidationError:
            raise
        except Exception as exc:
            logger.error(f"Error validating DOB: {exc}", exc_info=True)
            raise serializers.ValidationError({"code": "VALIDATION_ERROR", "message": "Failed to validate DOB"})

    def validate_station_id(self, value):
        try:
            if not VotingStation.objects.filter(pk=value).exists():
                logger.warning(f"Invalid station ID selected: {value}")
                raise serializers.ValidationError({
                    "code": "INVALID_STATION",
                    "message": "Invalid or inactive voting station."
                })
            return value
        except serializers.ValidationError:
            raise
        except Exception as exc:
            logger.error(f"Error validating station ID: {exc}", exc_info=True)
            raise serializers.ValidationError({"code": "VALIDATION_ERROR", "message": "Failed to validate station"})

    def validate(self, data):
        try:
            if data.get("password") != data.get("confirm_password"):
                logger.warning("Password mismatch during registration validation.")
                raise serializers.ValidationError({
                    "code": "PASSWORD_MISMATCH",
                    "message": "Passwords do not match."
                })
            return data
        except serializers.ValidationError:
            raise
        except Exception as exc:
            logger.error(f"Error in general validation: {exc}", exc_info=True)
            raise serializers.ValidationError({"code": "VALIDATION_ERROR", "message": "Validation failed"})


class AdminCreateSerializer(serializers.Serializer):
    username = serializers.CharField(max_length=150)
    full_name = serializers.CharField(max_length=200)
    email = serializers.EmailField()
    role = serializers.ChoiceField(choices=[
        User.Role.SUPER_ADMIN,
        User.Role.ELECTION_OFFICER,
        User.Role.STATION_MANAGER,
        User.Role.AUDITOR,
        User.Role.VOTER,
    ])
    password = serializers.CharField(min_length=6, write_only=True)

    def validate_username(self, value):
        try:
            if User.objects.filter(username=value).exists():
                logger.warning(f"Duplicate admin username attempt: {value}")
                raise serializers.ValidationError({
                    "code": "DUPLICATE_USERNAME",
                    "message": "Username already exists."
                })
            return value
        except serializers.ValidationError:
            raise
        except Exception as exc:
            logger.error(f"Error validating username: {exc}", exc_info=True)
            raise serializers.ValidationError({"code": "VALIDATION_ERROR", "message": "Validation failed"})


class ChangePasswordSerializer(serializers.Serializer):
    current_password = serializers.CharField(write_only=True)
    new_password = serializers.CharField(min_length=6, write_only=True)
    confirm_password = serializers.CharField(min_length=6, write_only=True)

    def validate(self, data):
        if data.get("new_password") != data.get("confirm_password"):
            logger.warning("Password mismatch in change password validation.")
            raise serializers.ValidationError({"confirm_password": {"code": "PASSWORD_MISMATCH", "message": "Passwords do not match."}})
        return data


class VoterListSerializer(serializers.ModelSerializer):
    full_name = serializers.SerializerMethodField()
    voter_card_number = serializers.CharField(source="voter_profile.voter_card_number")
    station_id = serializers.IntegerField(source="voter_profile.station_id")
    age = serializers.ReadOnlyField(source="voter_profile.age")
    gender = serializers.CharField(source="voter_profile.gender")
    national_id = serializers.CharField(source="voter_profile.national_id")

    class Meta:
        model = User
        fields = [
            "id", "full_name", "voter_card_number", "national_id",
            "station_id", "age", "gender", "is_verified", "is_active",
        ]

    def get_full_name(self, obj):
        return obj.get_full_name()


class AdminListSerializer(serializers.ModelSerializer):
    full_name = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ["id", "username", "full_name", "email", "role", "is_active", "date_joined"]

    def get_full_name(self, obj):
        return obj.first_name + " " + obj.last_name