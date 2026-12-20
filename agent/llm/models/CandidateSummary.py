from typing import Optional
from pydantic import BaseModel, Field

class CandidateSummary(BaseModel):
    """
    Represents a candidate's profile summary.
    """

    name: str = Field(
        description="Full name of the candidate"
    )
    email: str = Field(
        description="Email address of the candidate"
    )
    profile_summary: Optional[str] = Field(
        default=None,
        description="A brief summary of the candidate's professional profile, experience, and skills"
    )

    grade: Optional[int] = Field(
        default=0,
        description="A candidate's grade. The grade is on the scale of 0 to 10."
    )
