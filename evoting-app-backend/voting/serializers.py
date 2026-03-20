from rest_framework import serializers
from core.logging_config import get_logger

logger = get_logger('info')


class CastVoteItemSerializer(serializers.Serializer):
    poll_position_id = serializers.IntegerField()
    candidate_id = serializers.IntegerField(required=False, allow_null=True, default=None)
    abstain = serializers.BooleanField(default=False)


class CastVoteSerializer(serializers.Serializer):
    poll_id = serializers.IntegerField()
    votes = CastVoteItemSerializer(many=True)

    def validate_votes(self, value):
        try:
            for item in value:
                if item.get("abstain") and item.get("candidate_id"):
                    logger.warning("Invalid vote mapping: Cannot abstain and select candidate")
                    raise serializers.ValidationError({
                        "code": "INVALID_VOTE",
                        "message": "Cannot both abstain and select a candidate."
                    })
            return value
        except serializers.ValidationError:
            raise
        except Exception as exc:
            logger.error(f"Error validating votes: {exc}", exc_info=True)
            raise serializers.ValidationError({"code": "VALIDATION_ERROR", "message": "Failed to validate votes."})


class VoteHistorySerializer(serializers.Serializer):
    poll_id = serializers.IntegerField()
    poll_title = serializers.CharField()
    poll_status = serializers.CharField()
    election_type = serializers.CharField()
    positions = serializers.ListField()


class PositionResultSerializer(serializers.Serializer):
    position_id = serializers.IntegerField()
    position_title = serializers.CharField()
    max_winners = serializers.IntegerField()
    results = serializers.ListField()
    abstain_count = serializers.IntegerField()
    total_votes = serializers.IntegerField()


class PollResultSerializer(serializers.Serializer):
    poll_id = serializers.IntegerField()
    poll_title = serializers.CharField()
    status = serializers.CharField()
    election_type = serializers.CharField()
    total_votes_cast = serializers.IntegerField()
    total_eligible = serializers.IntegerField()
    turnout_percentage = serializers.FloatField()
    positions = PositionResultSerializer(many=True)


class StationResultSerializer(serializers.Serializer):
    station_id = serializers.IntegerField()
    station_name = serializers.CharField()
    station_location = serializers.CharField()
    registered_voters = serializers.IntegerField()
    voters_voted = serializers.IntegerField()
    turnout_percentage = serializers.FloatField()
    positions = serializers.ListField()