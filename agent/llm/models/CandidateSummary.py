from typing import Optional

from pydantic import BaseModel, Field
from typing import List

# 1. Define your predefined object.
class CandidateSummary(BaseModel):
    """
    Represents a candidate's profile summary.
    """

    name: str = Field(
        description="Full name of the candidate."
    )
    email: str = Field(
        description="Email address of the candidate."
    )
    profile_summary: Optional[str] = Field(
        default=None,
        description="A brief summary of the candidate's professional profile, experience, and skills",
    )
    score: Optional[int] = Field(
        default=0,
        description="A candidate's match score. The score is out of 100%",
    )
    key_strengths: Optional[str] = Field(
        default=None,
        description="A candidate's key strengths.",
    )
    gap: Optional[str] = Field(
        default=None,
        description="A candidate's gap between their experience and job description.",
    )
    strong_skills: Optional[str] = Field(
        default=None,
        description="A candidate's strong skills.",
    )
    missing_skills: Optional[str] = Field(
        default=None,
        description="A candidate's missing skills.",
    )

# 2. Wrap the list in a root container object
class CandidateList(BaseModel):
    candidates: List[CandidateSummary] = Field(
        description="A list of relevant candidate summary derived strictly from the context."
    )
