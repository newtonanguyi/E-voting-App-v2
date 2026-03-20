from django.db import transaction

from audit.services import AuditService
from elections.models import Candidate, Poll, PollPosition, Position, VotingStation

from core.exceptions import (
    ValidationException, ResourceNotFoundException,
    InvalidStateException, DatabaseException
)
from core.logging_config import get_logger
from core.decorators import log_method_execution


class CandidateService:
    def __init__(self):
        self._audit = AuditService()
        self.logger = get_logger('info')

    @log_method_execution('info')
    def create(self, validated_data, created_by):
        self.logger.debug(f"Creating candidate by {created_by.username}")
        try:
            candidate = Candidate.objects.create(created_by=created_by, **validated_data)
            self.logger.info(f"Candidate created: {candidate.full_name}")
            self._audit.log(
                "CREATE_CANDIDATE",
                created_by.username,
                f"Created candidate: {candidate.full_name} (ID: {candidate.id})",
            )
            return candidate
        except Exception as e:
            self.logger.error(f"Failed to create candidate: {e}", exc_info=True)
            raise DatabaseException(f"Error creating candidate: {str(e)}") from e

    @log_method_execution('info')
    def update(self, candidate, validated_data, updated_by):
        self.logger.debug(f"Updating candidate ID: {candidate.id} by {updated_by.username}")
        try:
            for key, value in validated_data.items():
                setattr(candidate, key, value)
            candidate.save()
            self.logger.info(f"Candidate updated: {candidate.full_name}")
            self._audit.log(
                "UPDATE_CANDIDATE",
                updated_by.username,
                f"Updated candidate: {candidate.full_name} (ID: {candidate.id})",
            )
            return candidate
        except Exception as e:
            self.logger.error(f"Failed to update candidate {candidate.id}: {e}", exc_info=True)
            raise DatabaseException(f"Error updating candidate: {str(e)}") from e

    @log_method_execution('info')
    def deactivate(self, candidate_id, deleted_by):
        self.logger.debug(f"Deactivating candidate ID: {candidate_id} by {deleted_by.username}")
        try:
            candidate = Candidate.objects.get(pk=candidate_id)
        except Candidate.DoesNotExist:
            raise ResourceNotFoundException(f"Candidate with ID {candidate_id} not found")

        candidate.is_active = False
        candidate.save(update_fields=["is_active"])
        self.logger.info(f"Candidate deactivated: {candidate.full_name}")
        self._audit.log(
            "DELETE_CANDIDATE",
            deleted_by.username,
            f"Deactivated candidate: {candidate.full_name} (ID: {candidate.id})",
        )
        return candidate

    @log_method_execution('info')
    def search(self, query_params):
        qs = Candidate.objects.all()
        if name := query_params.get("name"):
            qs = qs.filter(full_name__icontains=name)
        if party := query_params.get("party"):
            qs = qs.filter(party__icontains=party)
        if education := query_params.get("education"):
            qs = qs.filter(education=education)
        if min_age := query_params.get("min_age"):
            qs = [c for c in qs if c.age >= int(min_age)]
            return qs
        if max_age := query_params.get("max_age"):
            qs = [c for c in qs if c.age <= int(max_age)]
            return qs
        return qs


class VotingStationService:
    def __init__(self):
        self._audit = AuditService()
        self.logger = get_logger('info')

    @log_method_execution('info')
    def create(self, validated_data, created_by):
        self.logger.debug(f"Creating voting station by {created_by.username}")
        try:
            station = VotingStation.objects.create(created_by=created_by, **validated_data)
            self.logger.info(f"Station created: {station.name}")
            self._audit.log(
                "CREATE_STATION",
                created_by.username,
                f"Created station: {station.name} (ID: {station.id})",
            )
            return station
        except Exception as e:
            self.logger.error(f"Failed to create station: {e}", exc_info=True)
            raise DatabaseException(f"Error creating station: {str(e)}") from e

    @log_method_execution('info')
    def update(self, station, validated_data, updated_by):
        self.logger.debug(f"Updating voting station ID: {station.id} by {updated_by.username}")
        try:
            for key, value in validated_data.items():
                setattr(station, key, value)
            station.save()
            self.logger.info(f"Station updated: {station.name}")
            self._audit.log(
                "UPDATE_STATION",
                updated_by.username,
                f"Updated station: {station.name} (ID: {station.id})",
            )
            return station
        except Exception as e:
            self.logger.error(f"Failed to update station {station.id}: {e}", exc_info=True)
            raise DatabaseException(f"Error updating station: {str(e)}") from e

    @log_method_execution('info')
    def deactivate(self, station_id, deleted_by):
        self.logger.debug(f"Deactivating voting station ID: {station_id} by {deleted_by.username}")
        try:
            station = VotingStation.objects.get(pk=station_id)
        except VotingStation.DoesNotExist:
            raise ResourceNotFoundException(f"Station with ID {station_id} not found")

        station.is_active = False
        station.save(update_fields=["is_active"])
        self.logger.info(f"Station deactivated: {station.name}")
        self._audit.log(
            "DELETE_STATION",
            deleted_by.username,
            f"Deactivated station: {station.name} (ID: {station.id})",
        )
        return station


class PositionService:
    def __init__(self):
        self._audit = AuditService()
        self.logger = get_logger('info')

    @log_method_execution('info')
    def create(self, validated_data, created_by):
        self.logger.debug(f"Creating position by {created_by.username}")
        try:
            position = Position.objects.create(created_by=created_by, **validated_data)
            self.logger.info(f"Position created: {position.title}")
            self._audit.log(
                "CREATE_POSITION",
                created_by.username,
                f"Created position: {position.title} (ID: {position.id})",
            )
            return position
        except Exception as e:
            self.logger.error(f"Failed to create position: {e}", exc_info=True)
            raise DatabaseException(f"Error creating position: {str(e)}") from e

    @log_method_execution('info')
    def update(self, position, validated_data, updated_by):
        self.logger.debug(f"Updating position ID: {position.id} by {updated_by.username}")
        try:
            for key, value in validated_data.items():
                setattr(position, key, value)
            position.save()
            self.logger.info(f"Position updated: {position.title}")
            self._audit.log(
                "UPDATE_POSITION",
                updated_by.username,
                f"Updated position: {position.title} (ID: {position.id})",
            )
            return position
        except Exception as e:
            self.logger.error(f"Failed to update position {position.id}: {e}", exc_info=True)
            raise DatabaseException(f"Error updating position: {str(e)}") from e

    @log_method_execution('info')
    def deactivate(self, position_id, deleted_by):
        self.logger.debug(f"Deactivating position ID: {position_id} by {deleted_by.username}")
        try:
            position = Position.objects.get(pk=position_id)
        except Position.DoesNotExist:
            raise ResourceNotFoundException(f"Position with ID {position_id} not found")

        position.is_active = False
        position.save(update_fields=["is_active"])
        self.logger.info(f"Position deactivated: {position.title}")
        self._audit.log(
            "DELETE_POSITION",
            deleted_by.username,
            f"Deactivated position: {position.title} (ID: {position.id})",
        )
        return position


class PollService:
    def __init__(self):
        self._audit = AuditService()
        self.logger = get_logger('info')

    @log_method_execution('info')
    @transaction.atomic
    def create(self, validated_data, created_by):
        self.logger.debug(f"Creating poll by {created_by.username}")
        try:
            poll = Poll.objects.create(
                title=validated_data["title"],
                description=validated_data.get("description", ""),
                election_type=validated_data["election_type"],
                start_date=validated_data["start_date"],
                end_date=validated_data["end_date"],
                status=Poll.Status.DRAFT,
                created_by=created_by,
            )
            poll.stations.set(
                VotingStation.objects.filter(pk__in=validated_data["station_ids"])
            )
            for pos_id in validated_data["position_ids"]:
                PollPosition.objects.create(
                    poll=poll,
                    position_id=pos_id,
                )
            self.logger.info(f"Poll created: {poll.title}")
            self._audit.log(
                "CREATE_POLL",
                created_by.username,
                f"Created poll: {poll.title} (ID: {poll.id})",
            )
            return poll
        except Exception as e:
            self.logger.error(f"Failed to create poll: {e}", exc_info=True)
            raise DatabaseException(f"Error creating poll: {str(e)}") from e

    @log_method_execution('info')
    def update(self, poll, validated_data, updated_by):
        self.logger.debug(f"Updating poll ID: {poll.id} by {updated_by.username}")
        if poll.status == Poll.Status.OPEN:
            self.logger.warning(f"Attempt to update open poll: {poll.id}")
            raise InvalidStateException("Cannot update an open poll. Close it first.")
            
        try:
            for key, value in validated_data.items():
                setattr(poll, key, value)
            poll.save()
            self.logger.info(f"Poll updated: {poll.title}")
            self._audit.log(
                "UPDATE_POLL",
                updated_by.username,
                f"Updated poll: {poll.title} (ID: {poll.id})",
            )
            return poll
        except Exception as e:
            self.logger.error(f"Failed to update poll {poll.id}: {e}", exc_info=True)
            raise DatabaseException(f"Error updating poll: {str(e)}") from e

    @log_method_execution('info')
    @transaction.atomic
    def delete(self, poll_id, deleted_by):
        self.logger.debug(f"Deleting poll ID: {poll_id} by {deleted_by.username}")
        try:
            poll = Poll.objects.get(pk=poll_id)
        except Poll.DoesNotExist:
            raise ResourceNotFoundException(f"Poll with ID {poll_id} not found")

        if poll.status == Poll.Status.OPEN:
            self.logger.warning(f"Attempt to delete open poll: {poll.id}")
            raise InvalidStateException("Cannot delete an open poll. Close it first.")
            
        try:
            title = poll.title
            poll.delete()
            self.logger.info(f"Poll deleted: {title}")
            self._audit.log(
                "DELETE_POLL",
                deleted_by.username,
                f"Deleted poll: {title}",
            )
        except Exception as e:
            self.logger.error(f"Failed to delete poll {poll_id}: {e}", exc_info=True)
            raise DatabaseException(f"Error deleting poll: {str(e)}") from e

    @log_method_execution('info')
    def toggle_status(self, poll_id, action, toggled_by):
        self.logger.debug(f"Toggling poll status. ID: {poll_id}, Action: {action}")
        try:
            poll = Poll.objects.prefetch_related("poll_positions__candidates").get(pk=poll_id)
        except Poll.DoesNotExist:
            raise ResourceNotFoundException(f"Poll with ID {poll_id} not found")

        if action == "open":
            if poll.status not in (Poll.Status.DRAFT, Poll.Status.CLOSED):
                raise InvalidStateException(f"Cannot open a poll with status: {poll.status}")
            if poll.status == Poll.Status.DRAFT:
                has_candidates = any(
                    pp.candidates.exists() for pp in poll.poll_positions.all()
                )
                if not has_candidates:
                    raise InvalidStateException("Cannot open - no candidates assigned.")
            poll.status = Poll.Status.OPEN
            log_action = "OPEN_POLL" if poll.status == Poll.Status.DRAFT else "REOPEN_POLL"
        elif action == "close":
            if poll.status != Poll.Status.OPEN:
                raise InvalidStateException("Only open polls can be closed.")
            poll.status = Poll.Status.CLOSED
            log_action = "CLOSE_POLL"
        else:
            raise ValidationException(f"Invalid action: {action}")

        try:
            poll.save(update_fields=["status"])
            self.logger.info(f"Poll {poll.id} status changed to {poll.status}")
            self._audit.log(
                log_action,
                toggled_by.username,
                f"{log_action.replace('_', ' ').title()}: {poll.title}",
            )
            return poll
        except Exception as e:
            self.logger.error(f"Failed to toggle poll status {poll_id}: {e}", exc_info=True)
            raise DatabaseException(f"Error toggling poll status: {str(e)}") from e

    @log_method_execution('info')
    def assign_candidates(self, poll_position_id, candidate_ids, assigned_by):
        self.logger.debug(f"Assigning candidates to poll position ID: {poll_position_id}")
        try:
            poll_position = PollPosition.objects.select_related("poll", "position").get(
                pk=poll_position_id
            )
        except PollPosition.DoesNotExist:
            raise ResourceNotFoundException(f"PollPosition with ID {poll_position_id} not found")

        if poll_position.poll.status == Poll.Status.OPEN:
            raise InvalidStateException("Cannot modify candidates of an open poll.")

        try:
            eligible = Candidate.objects.filter(
                pk__in=candidate_ids,
                is_active=True,
                is_approved=True,
            )
            poll_position.candidates.set(eligible)

            self.logger.info(f"Assigned {eligible.count()} candidates to poll position {poll_position_id}")
            self._audit.log(
                "ASSIGN_CANDIDATES",
                assigned_by.username,
                f"Assigned {eligible.count()} candidates to {poll_position.position.title} "
                f"in poll: {poll_position.poll.title}",
            )
            return poll_position
        except Exception as e:
            self.logger.error(f"Failed to assign candidates for poll position {poll_position_id}: {e}", exc_info=True)
            raise DatabaseException(f"Error assigning candidates: {str(e)}") from e