from typing import Any, Dict, List

from langgraph.graph import END, START

from .parentGraphInfo import ParentGraphInfo


class ResumeEvaluationGraphInfo(ParentGraphInfo):

    def get_nodes(self) -> List[str]:
        return [
            "review_resume",
            "select_candidate",
            "schedule_interview",
            "gmail_agent",
        ]

    def get_edges(self) -> Dict[Any, Any]:
        return {
            START: "review_resume",
            "review_resume": "select_candidate",
            "select_candidate": "schedule_interview",
            "schedule_interview": "gmail_agent",
            "gmail_agent": END,
        }
