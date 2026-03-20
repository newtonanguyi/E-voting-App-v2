from collections import defaultdict

from django.contrib.auth import get_user_model
from django.db import transaction
from django.db.models import Count, Q

from audit.services import AuditService
from elections.models import Candidate, Poll, PollPosition
from voting.models import Vote

from core.exceptions import (
    EVotingException, ValidationException, ResourceNotFoundException,
    InvalidStateException, DatabaseException, BusinessRuleException,
    PollNotOpenException
)
from core.logging_config import get_logger
from core.decorators import log_method_execution

User = get_user_model()


class VoteCastingService:
    def __init__(self):
        self._audit = AuditService()
        self.logger = get_logger('info')

    @log_method_execution('info')
    @transaction.atomic
    def cast(self, voter, validated_data):
        poll_id = validated_data["poll_id"]
        self.logger.debug(f"Voter {voter.voter_profile.voter_card_number} casting vote in poll {poll_id}")
        
        try:
            poll = Poll.objects.prefetch_related(
                "poll_positions__candidates", "stations"
            ).get(pk=poll_id)
        except Poll.DoesNotExist:
            raise ResourceNotFoundException(f"Poll with ID {poll_id} not found")

        self._validate_poll_eligibility(voter, poll)

        try:
            created_votes = []
            for vote_item in validated_data["votes"]:
                try:
                    pp = PollPosition.objects.get(pk=vote_item["poll_position_id"])
                except PollPosition.DoesNotExist:
                    raise ValidationException(f"Invalid poll position: {vote_item['poll_position_id']}")
                    
                self._validate_position_vote(pp, poll, vote_item)

                vote = Vote(
                    poll=poll,
                    poll_position=pp,
                    voter=voter,
                    station=voter.voter_profile.station,
                    abstained=vote_item.get("abstain", False),
                )
                if not vote.abstained:
                    vote.candidate_id = vote_item["candidate_id"]
                vote.save()
                created_votes.append(vote)

            vote_hash = created_votes[0].vote_hash if created_votes else ""
            self.logger.info(f"Votes cast successfully. Hash: {vote_hash}")
            self._audit.log(
                "CAST_VOTE",
                voter.voter_profile.voter_card_number,
                f"Voted in poll: {poll.title} (Hash: {vote_hash})",
            )
            return created_votes
        except EVotingException:
            raise
        except Exception as e:
            self.logger.error(f"Failed to cast vote: {e}", exc_info=True)
            raise DatabaseException(f"Error casting vote: {str(e)}") from e

    def _validate_poll_eligibility(self, voter, poll):
        if poll.status != Poll.Status.OPEN:
            self.logger.warning(f"Voting failed: Poll {poll.id} not open")
            raise PollNotOpenException("This poll is not currently open for voting.")

        if not hasattr(voter, 'voter_profile') or not voter.voter_profile.station_id:
            raise InvalidStateException("Voter has no assigned station")

        if not poll.stations.filter(pk=voter.voter_profile.station_id).exists():
            self.logger.warning(f"Voting failed: Station mismatch for voter {voter.id} and poll {poll.id}")
            raise BusinessRuleException("Your station is not assigned to this poll.")

    def _validate_position_vote(self, poll_position, poll, vote_item):
        if poll_position.poll_id != poll.id:
            raise ValidationException(
                f"Position {poll_position.id} does not belong to this poll."
            )
        if not vote_item.get("abstain") and vote_item.get("candidate_id"):
            if not poll_position.candidates.filter(pk=vote_item["candidate_id"]).exists():
                raise ValidationException(
                    f"Candidate {vote_item['candidate_id']} is not assigned to this position."
                )


class VoteHistoryService:
    def __init__(self):
        self.logger = get_logger('info')

    @log_method_execution('info')
    def get_voter_history(self, voter):
        self.logger.debug(f"Fetching voting history for voter {voter.id}")
        try:
            voted_poll_ids = (
                Vote.objects.filter(voter=voter)
                .values_list("poll_id", flat=True)
                .distinct()
            )
            polls = Poll.objects.filter(pk__in=voted_poll_ids)
            history = []
            for poll in polls:
                positions = []
                votes = Vote.objects.filter(voter=voter, poll=poll).select_related(
                    "poll_position__position", "candidate"
                )
                for vote in votes:
                    positions.append({
                        "position_title": vote.poll_position.position.title,
                        "candidate_name": vote.candidate.full_name if vote.candidate else None,
                        "abstained": vote.abstained,
                    })
                history.append({
                    "poll_id": poll.id,
                    "poll_title": poll.title,
                    "poll_status": poll.status,
                    "election_type": poll.election_type,
                    "positions": positions,
                })
            return history
        except Exception as e:
            self.logger.error(f"Error fetching vote history: {e}", exc_info=True)
            raise DatabaseException(f"Error retrieving vote history: {str(e)}") from e


class ResultsService:
    def __init__(self):
        self.logger = get_logger('info')

    @log_method_execution('info')
    def get_poll_results(self, poll_id):
        self.logger.debug(f"Fetching global results for poll ID {poll_id}")
        try:
            poll = Poll.objects.prefetch_related(
                "poll_positions__position",
                "poll_positions__candidates",
                "stations",
            ).get(pk=poll_id)
        except Poll.DoesNotExist:
            raise ResourceNotFoundException(f"Poll with ID {poll_id} not found")

        try:
            total_eligible = User.objects.filter(
                role=User.Role.VOTER,
                is_verified=True,
                voter_profile__station__in=poll.stations.all(),
            ).count()

            total_votes_cast = poll.total_votes_cast
            turnout = (total_votes_cast / total_eligible * 100) if total_eligible > 0 else 0

            positions = []
            for pp in poll.poll_positions.all():
                position_data = self._get_position_results(pp)
                positions.append(position_data)

            return {
                "poll_id": poll.id,
                "poll_title": poll.title,
                "status": poll.status,
                "election_type": poll.election_type,
                "total_votes_cast": total_votes_cast,
                "total_eligible": total_eligible,
                "turnout_percentage": round(turnout, 1),
                "positions": positions,
            }
        except Exception as e:
            self.logger.error(f"Error generating poll results: {e}", exc_info=True)
            raise DatabaseException(f"Error generating results: {str(e)}") from e

    def _get_position_results(self, poll_position):
        votes = Vote.objects.filter(poll_position=poll_position)
        total = votes.count()
        abstain_count = votes.filter(abstained=True).count()

        candidate_votes = (
            votes.filter(abstained=False)
            .values("candidate_id", "candidate__full_name", "candidate__party")
            .annotate(count=Count("id"))
            .order_by("-count")
        )

        results = []
        for rank, cv in enumerate(candidate_votes, 1):
            pct = (cv["count"] / total * 100) if total > 0 else 0
            results.append({
                "rank": rank,
                "candidate_id": cv["candidate_id"],
                "candidate_name": cv["candidate__full_name"],
                "party": cv["candidate__party"],
                "vote_count": cv["count"],
                "percentage": round(pct, 1),
                "is_winner": rank <= poll_position.position.max_winners,
            })

        return {
            "position_id": poll_position.position.id,
            "position_title": poll_position.position.title,
            "max_winners": poll_position.position.max_winners,
            "results": results,
            "abstain_count": abstain_count,
            "total_votes": total,
        }

    @log_method_execution('info')
    def get_station_results(self, poll_id):
        self.logger.debug(f"Fetching station-wise results for poll ID {poll_id}")
        try:
            poll = Poll.objects.prefetch_related(
                "stations", "poll_positions__position"
            ).get(pk=poll_id)
        except Poll.DoesNotExist:
            raise ResourceNotFoundException(f"Poll with ID {poll_id} not found")

        try:
            station_data = []
            for station in poll.stations.all():
                registered = User.objects.filter(
                    role=User.Role.VOTER,
                    is_verified=True,
                    is_active=True,
                    voter_profile__station=station,
                ).count()

                station_votes = Vote.objects.filter(poll=poll, station=station)
                voters_voted = station_votes.values("voter").distinct().count()
                turnout = (voters_voted / registered * 100) if registered > 0 else 0

                positions = []
                for pp in poll.poll_positions.all():
                    pos_votes = station_votes.filter(poll_position=pp)
                    pos_total = pos_votes.count()
                    abstain = pos_votes.filter(abstained=True).count()

                    candidates = (
                        pos_votes.filter(abstained=False)
                        .values("candidate_id", "candidate__full_name", "candidate__party")
                        .annotate(count=Count("id"))
                        .order_by("-count")
                    )

                    positions.append({
                        "position_title": pp.position.title,
                        "candidates": [
                            {
                                "name": c["candidate__full_name"],
                                "party": c["candidate__party"],
                                "votes": c["count"],
                                "percentage": round(
                                    c["count"] / pos_total * 100, 1
                                ) if pos_total > 0 else 0,
                            }
                            for c in candidates
                        ],
                        "abstain_count": abstain,
                        "total": pos_total,
                    })

                station_data.append({
                    "station_id": station.id,
                    "station_name": station.name,
                    "station_location": station.location,
                    "registered_voters": registered,
                    "voters_voted": voters_voted,
                    "turnout_percentage": round(turnout, 1),
                    "positions": positions,
                })

            return station_data
        except Exception as e:
            self.logger.error(f"Error generating station results: {e}", exc_info=True)
            raise DatabaseException(f"Error generating station results: {str(e)}") from e


class StatisticsService:
    def __init__(self):
        self.logger = get_logger('info')

    @log_method_execution('info')
    def get_system_overview(self):
        self.logger.debug("Fetching system overview statistics")
        try:
            candidates = Candidate.objects.all()
            voters = User.objects.filter(role=User.Role.VOTER)
            from elections.models import VotingStation
            stations = VotingStation.objects.all()
            polls = Poll.objects.all()

            return {
                "candidates": {
                    "total": candidates.count(),
                    "active": candidates.filter(is_active=True).count(),
                },
                "voters": {
                    "total": voters.count(),
                    "verified": voters.filter(is_verified=True).count(),
                    "active": voters.filter(is_active=True).count(),
                },
                "stations": {
                    "total": stations.count(),
                    "active": stations.filter(is_active=True).count(),
                },
                "polls": {
                    "total": polls.count(),
                    "open": polls.filter(status=Poll.Status.OPEN).count(),
                    "closed": polls.filter(status=Poll.Status.CLOSED).count(),
                    "draft": polls.filter(status=Poll.Status.DRAFT).count(),
                },
                "total_votes": Vote.objects.count(),
            }
        except Exception as e:
            self.logger.error(f"Error fetching system overview: {e}", exc_info=True)
            raise DatabaseException(f"Failed to fetch system statistics: {str(e)}") from e

    @log_method_execution('info')
    def get_voter_demographics(self):
        self.logger.debug("Fetching voter demographics")
        try:
            from accounts.models import VoterProfile

            profiles = VoterProfile.objects.select_related("user").filter(
                user__role=User.Role.VOTER
            )

            gender_counts = (
                profiles.values("gender")
                .annotate(count=Count("id"))
                .order_by("gender")
            )

            age_groups = defaultdict(int)
            for profile in profiles:
                age = profile.age
                if age < 18:
                    age_groups["under_18"] += 1
                elif age <= 25:
                    age_groups["18-25"] += 1
                elif age <= 35:
                    age_groups["26-35"] += 1
                elif age <= 45:
                    age_groups["36-45"] += 1
                elif age <= 55:
                    age_groups["46-55"] += 1
                elif age <= 65:
                    age_groups["56-65"] += 1
                else:
                    age_groups["65+"] += 1

            return {
                "gender": list(gender_counts),
                "age_groups": dict(age_groups),
            }
        except Exception as e:
            self.logger.error(f"Error fetching demographics: {e}", exc_info=True)
            raise DatabaseException(f"Failed to fetch demographics: {str(e)}") from e

    @log_method_execution('info')
    def get_station_load(self):
        self.logger.debug("Fetching station load statistics")
        try:
            from elections.models import VotingStation

            stations = VotingStation.objects.filter(is_active=True)
            data = []
            for station in stations:
                data.append({
                    "station_id": station.id,
                    "station_name": station.name,
                    "registered": station.registered_voter_count,
                    "capacity": station.capacity,
                    "load_percentage": station.load_percentage,
                })
            return data
        except Exception as e:
            self.logger.error(f"Error fetching station load: {e}", exc_info=True)
            raise DatabaseException(f"Failed to fetch station load: {str(e)}") from e

    @log_method_execution('info')
    def get_party_distribution(self):
        self.logger.debug("Fetching party distribution")
        return list(
            Candidate.objects.filter(is_active=True)
            .values("party")
            .annotate(count=Count("id"))
            .order_by("-count")
        )

    @log_method_execution('info')
    def get_education_distribution(self):
        self.logger.debug("Fetching education distribution")
        return list(
            Candidate.objects.filter(is_active=True)
            .values("education")
            .annotate(count=Count("id"))
            .order_by("education")
        )