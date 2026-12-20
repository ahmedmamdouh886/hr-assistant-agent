from typing import TypedDict, Literal, Optional
from agent.llm.models.JobListing import JobListing
from agent.llm.models.CandidateSummary import CandidateSummary
from dbModels.Job import Job

class HRRecruitingState(TypedDict):
    position: str
    jd: Optional[str]
    jd_approved: Optional[bool]
    jd_suggestions: Optional[str]
    job_posted: Optional[bool]
    job_post_json: Optional[JobListing]
    job: Optional[Job]
    resume_reviewed: Optional[bool]
    application_threshold: Optional[int]
    current_number_of_application: Optional[int]
    schedule_interview: Optional[bool]
    candidate_selected: Optional[bool]
    offer_letter: Optional[str]
    offer_letter_specifications: Optional[str]
    offer_letter_approved: Optional[bool]
    offer_sent: Optional[bool]
    selected_candidate_data : Optional[CandidateSummary]
    is_running: Optional[bool]
    email_status: Optional[str]
    selected_interview_time_slot: Optional[str]
    selected_interview_date: Optional[str]
    messages: Optional[list[str]]
    status: Optional[Literal[
        "received_position",
        "jd_created",
        "jd_approved",
        "job_posted",
        "resume_reviewed",
        "offer_sent"
    ]]
