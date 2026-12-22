from dataclasses import dataclass
from typing import List, Optional, Dict, Any

@dataclass
class Application:
    job_id: int
    name: str
    email: str
    phone: str
    resume_url: str
    id: Optional[int] = None

    @classmethod
    def from_dict(cls, data: Dict[str, Any]):
        """Create a Job application from a dict."""

        return cls(
            id = data.get("id", None),
            job_id = data["job_id"],
            name = data["name"],
            email = data.get("email"),
            phone = data.get("phone"),
            resume_url = data.get("resume_url")
        )

    def to_dict(self):
        """Create a dict from a job application instance."""

        return {
            "id": self.id or None,
            "job_id": self.job_id,
            "name": self.name,
            "email": self.email,
            "phone": self.phone,
            "resume_url": self.resume_url,
        }
