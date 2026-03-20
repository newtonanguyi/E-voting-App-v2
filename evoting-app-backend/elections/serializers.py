from datetime import date, timedelta

from django.conf import settings
from rest_framework import serializers

from elections.models import Candidate, Poll, PollPosition, Position, VotingStation
from core.logging_config import get_logger

logger = get_logger('info')

class VotingStationSerializer(serializers.ModelSerializer):
    registered_voter_count = serializers.ReadOnlyField()
    load_percentage = serializers.ReadOnlyField()

    class Meta:
        model = VotingStation
        fields = [
            "id", "name", "location", "region", "capacity", "supervisor",
            "contact", "opening_time", "closing_time", "is_active",
            "registered_voter_count", "load_percentage", "created_at",
        ]
        read_only_fields = ["id", "created_at"]


class VotingStationCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = VotingStation
        fields = [
            "name", "location", "region", "capacity", "supervisor",
            "contact", "opening_time", "closing_time",
        ]

    def validate_capacity(self, value):
        try:
            if value < 0:
                logger.warning(f"Invalid capacity for voting station: {value}")
                raise serializers.ValidationError({"code": "INVALID_CAPACITY", "message": "Capacity must be positive."})
            return value
        except serializers.ValidationError:
            raise
        except Exception as exc:
            logger.error(f"Error validating station capacity: {exc}", exc_info=True)
            raise serializers.ValidationError({"code": "VALIDATION_ERROR", "message": "Failed to validate capacity."})


class CandidateSerializer(serializers.ModelSerializer):
    age = serializers.ReadOnlyField()
    education_display = serializers.CharField(source="get_education_display", read_only=True)

    class Meta:
        model = Candidate
        fields = [
            "id", "full_name", "national_id", "date_of_birth", "age",
            "gender", "education", "education_display", "party", "manifesto",
            "address", "phone", "email", "has_criminal_record",
            "years_experience", "is_active", "is_approved", "created_at",
        ]
        read_only_fields = ["id", "created_at"]


class CandidateCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Candidate
        fields = [
            "full_name", "national_id", "date_of_birth", "gender",
            "education", "party", "manifesto", "address", "phone",
            "email", "has_criminal_record", "years_experience",
        ]

    def validate_national_id(self, value):
        try:
            if Candidate.objects.filter(national_id=value).exists():
                logger.warning(f"Duplicate candidate national ID attempt: {value}")
                raise serializers.ValidationError({
                    "code": "DUPLICATE_RECORD", 
                    "message": "A candidate with this National ID already exists."
                })
            return value
        except serializers.ValidationError:
            raise
        except Exception as exc:
            logger.error(f"Error validating candidate national ID: {exc}", exc_info=True)
            raise serializers.ValidationError({"code": "VALIDATION_ERROR", "message": "Failed to validate candidate ID."})

    def validate_date_of_birth(self, value):
        try:
            today = date.today()
            age = today.year - value.year
            if age < settings.MIN_CANDIDATE_AGE:
                logger.warning(f"Candidate underage: {age}")
                raise serializers.ValidationError({
                    "code": "UNDERAGE", 
                    "message": f"Candidate must be at least {settings.MIN_CANDIDATE_AGE} years old."
                })
            if age > settings.MAX_CANDIDATE_AGE:
                logger.warning(f"Candidate overage: {age}")
                raise serializers.ValidationError({
                    "code": "OVERAGE", 
                    "message": f"Candidate must not be older than {settings.MAX_CANDIDATE_AGE}."
                })
            return value
        except serializers.ValidationError:
            raise
        except Exception as exc:
            logger.error(f"Error validating candidate DOB: {exc}", exc_info=True)
            raise serializers.ValidationError({"code": "VALIDATION_ERROR", "message": "Failed to validate DOB."})

    def validate_has_criminal_record(self, value):
        try:
            if value:
                logger.warning("Criminal record validation failed for candidate.")
                raise serializers.ValidationError({
                    "code": "CRIMINAL_RECORD", 
                    "message": "Candidates with criminal records are not eligible."
                })
            return value
        except serializers.ValidationError:
            raise
        except Exception as exc:
            logger.error(f"Error checking criminal record: {exc}", exc_info=True)
            raise serializers.ValidationError({"code": "VALIDATION_ERROR", "message": "Failed to check record."})


class CandidateUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Candidate
        fields = [
            "full_name", "national_id", "party", "manifesto", "phone",
            "email", "address", "years_experience",
        ]


class PositionSerializer(serializers.ModelSerializer):
    level_display = serializers.CharField(source="get_level_display", read_only=True)

    class Meta:
        model = Position
        fields = [
            "id", "title", "description", "level", "level_display",
            "max_winners", "min_candidate_age", "is_active", "created_at",
        ]
        read_only_fields = ["id", "created_at"]


class PositionCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Position
        fields = ["title", "description", "level", "max_winners", "min_candidate_age"]

    def validate_level(self, value):
        try:
            if value not in dict(Position.Level.choices):
                logger.warning(f"Invalid position level: {value}")
                raise serializers.ValidationError({"code": "INVALID_LEVEL", "message": "Invalid level."})
            return value
        except serializers.ValidationError:
            raise
        except Exception as exc:
            logger.error(f"Error validating position level: {exc}", exc_info=True)
            raise serializers.ValidationError({"code": "VALIDATION_ERROR", "message": "Failed to validate level."})

    def validate_max_winners(self, value):
        try:
            if value < 1:
                logger.warning(f"Invalid position max winners: {value}")
                raise serializers.ValidationError({"code": "INVALID_WINNERS", "message": "Must be at least 1."})
            return value
        except serializers.ValidationError:
            raise
        except Exception as exc:
            logger.error(f"Error validating max winners: {exc}", exc_info=True)
            raise serializers.ValidationError({"code": "VALIDATION_ERROR", "message": "Failed to validate winners."})


class PollPositionSerializer(serializers.ModelSerializer):
    position = PositionSerializer(read_only=True)
    candidates = CandidateSerializer(many=True, read_only=True)

    class Meta:
        model = PollPosition
        fields = ["id", "position", "candidates"]


class PollSerializer(serializers.ModelSerializer):
    poll_positions = PollPositionSerializer(many=True, read_only=True)
    total_votes_cast = serializers.ReadOnlyField()
    station_ids = serializers.PrimaryKeyRelatedField(
        source="stations", many=True, read_only=True
    )

    class Meta:
        model = Poll
        fields = [
            "id", "title", "description", "election_type", "start_date",
            "end_date", "status", "station_ids", "poll_positions",
            "total_votes_cast", "created_at",
        ]
        read_only_fields = ["id", "status", "created_at"]


class PollCreateSerializer(serializers.Serializer):
    title = serializers.CharField(max_length=300)
    description = serializers.CharField(required=False, default="")
    election_type = serializers.ChoiceField(choices=Poll.ElectionType.choices)
    start_date = serializers.DateField()
    end_date = serializers.DateField()
    position_ids = serializers.ListField(child=serializers.IntegerField(), min_length=1)
    station_ids = serializers.ListField(child=serializers.IntegerField(), min_length=1)

    def validate(self, data):
        try:
            if data["end_date"] < data["start_date"]:
                logger.warning("Poll end date before start date")
                raise serializers.ValidationError({"end_date": {"code": "INVALID_DATES", "message": "End date must be after start date."}})
            
            invalid_positions = set(data["position_ids"]) - set(
                Position.objects.filter(
                    pk__in=data["position_ids"]
                ).values_list("pk", flat=True)
            )
            if invalid_positions:
                logger.warning(f"Invalid positions for poll: {invalid_positions}")
                raise serializers.ValidationError(
                    {"position_ids": {"code": "INVALID_POSITIONS", "message": f"Invalid or inactive positions: {invalid_positions}"}}
                )
                
            invalid_stations = set(data["station_ids"]) - set(
                VotingStation.objects.filter(
                    pk__in=data["station_ids"], is_active=True
                ).values_list("pk", flat=True)
            )
            if invalid_stations:
                logger.warning(f"Invalid stations for poll: {invalid_stations}")
                raise serializers.ValidationError(
                    {"station_ids": {"code": "INVALID_STATIONS", "message": f"Invalid or inactive stations: {invalid_stations}"}}
                )
                
            return data
        except serializers.ValidationError:
            raise
        except Exception as exc:
            logger.error(f"Error validating poll creation: {exc}", exc_info=True)
            raise serializers.ValidationError({"code": "VALIDATION_ERROR", "message": "Failed to validate poll."})


class PollUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Poll
        fields = ["title", "description", "election_type", "start_date", "end_date"]


class AssignCandidatesSerializer(serializers.Serializer):
    poll_position_id = serializers.IntegerField()
    candidate_ids = serializers.ListField(child=serializers.IntegerField())

    def validate_candidate_ids(self, value):
        try:
            existing = set(
                Candidate.objects.filter(pk__in=value, is_active=True)
                .values_list("pk", flat=True)
            )
            invalid = set(value) - existing
            if invalid:
                logger.warning(f"Assign candidates failed. Invalid candidates: {invalid}")
                raise serializers.ValidationError({
                    "code": "INVALID_CANDIDATES",
                    "message": f"Invalid or ineligible candidates: {invalid}"
                })
            return value
        except serializers.ValidationError:
            raise
        except Exception as exc:
            logger.error(f"Error validating candidates for assign: {exc}", exc_info=True)
            raise serializers.ValidationError({"code": "VALIDATION_ERROR", "message": "Failed to validate candidates."})