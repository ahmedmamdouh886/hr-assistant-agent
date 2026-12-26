from langgraph.graph import END, START

from .routers import route_interview_schedule, route_jd_approval, route_on_threshold


class GraphBuilder:

    @staticmethod
    def get_nodes():
        return [
            "get_position",
            "make_jd",
            "approve_jd",
            "jd_suggestions",
            "create_job_posting_data",
            "post_job",
            "tweak_job_post",
            "review_resume",
            "approve_shortlisted_candidates",
            "schedule_interview",
            "gmail_agent",
            "check_application_threshold",
        ]

    @staticmethod
    def get_edges():
        return {
            START: "get_position",
            "get_position": "make_jd",
            "make_jd": "approve_jd",
            "create_job_posting_data": "post_job",
            "jd_suggestions": "make_jd",
            "review_resume": "approve_shortlisted_candidates",
            "tweak_job_post": "post_job",
            "post_job": "check_application_threshold",
            "schedule_interview": "gmail_agent",
            "gmail_agent": END,
        }

    @staticmethod
    def get_conditional_edges():
        return [
            {
                "source": "approve_jd",
                "path": route_jd_approval,
                "path_map": {
                    "create_job_posting_data": "create_job_posting_data",
                    "jd_suggestions": "jd_suggestions",
                },
            },
            {
                "source": "check_application_threshold",
                "path": route_on_threshold,
                "path_map": {
                    "review_resume": "review_resume",
                    "tweak_job_post": "tweak_job_post",
                },
            },
            {
                "source": "approve_shortlisted_candidates",
                "path": route_interview_schedule,
                "path_map": {
                    "schedule_interview": "schedule_interview",
                    "tweak_job_post": "tweak_job_post",
                },
            },
        ]
