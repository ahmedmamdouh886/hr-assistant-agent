from typing import Literal, Optional, TypedDict

from agent.llm.models.CandidateSummary import CandidateSummary
from agent.llm.models.JobListing import JobListing
from domain.job.model.job import Job


class HRRecruitingState(TypedDict):
    """
    Represents HR Recruiting State.
    """

    position: str
    jd: Optional[str]
    jd_approved: Optional[bool]
    jd_suggestions: Optional[str]
    job_post_json: Optional[JobListing]
    job: Optional[Job]
    application_threshold: Optional[int]
    current_number_of_application: Optional[int]
    schedule_interview: Optional[bool]
    selected_candidate_data: Optional[CandidateSummary]
    selected_interview_time_slot: Optional[str]
    selected_interview_date: Optional[str]
    messages: Optional[list[str]]
    status: Optional[
        Literal[
            "received_position",
            "jd_created",
            "jd_approved",
            "job_posted",
            "resume_reviewed",
            "offer_sent",
        ]
    ]
