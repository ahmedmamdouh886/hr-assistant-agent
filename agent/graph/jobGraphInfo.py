from typing import Any, Dict, List

from langgraph.graph import END, START

from .parentGraphInfo import ParentGraphInfo
from .routers import route_jd_approval


class JobGraphInfo(ParentGraphInfo):

    def get_nodes(self) -> List[str]:
        return [
            "get_position",
            "make_jd",
            "approve_jd",
            "jd_suggestions",
            "create_job_posting_data",
            "post_job",
        ]

    def get_edges(self) -> Dict[Any, Any]:
        return {
            START: "get_position",
            "get_position": "make_jd",
            "make_jd": "approve_jd",
            "create_job_posting_data": "post_job",
            "jd_suggestions": "make_jd",
            "post_job": END,
        }

    def get_conditional_edges(self):
        return [
            {
                "source": "approve_jd",
                "path": route_jd_approval,
                "path_map": {
                    "create_job_posting_data": "create_job_posting_data",
                    "jd_suggestions": "jd_suggestions",
                },
            }
        ]
