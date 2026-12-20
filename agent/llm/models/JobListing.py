from typing import List
from pydantic import BaseModel, Field

class JobListing(BaseModel):
    """
    Represents a detailed job posting, based on the provided TypeScript interface.
    """

    title: str = Field(
        description='The title of the job position (e.g., "Senior Software Engineer")'
    )
    company: str = Field(
        description='The name of the company posting the job'
    )
    type: str = Field(
        description='The employment type (e.g., "Full-time", "Contract")'
    )
    description: str = Field(
        description='A detailed, markdown-formatted description of the job role'
    )
    requirements: List[str] = Field(
        description='A list of required skills or qualifications for the role'
    )
