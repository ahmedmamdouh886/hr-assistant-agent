from agent.graph.state import JobGraphState


def route_jd_approval(state: JobGraphState) -> str:
    """
    Routing based on job description approval.

    Args:
        state (JobGraphState): Current state.
    return:
        str: create_job_posting_data or jd_suggestions.
    """

    if state["jd_approved"]:
        return "create_job_posting_data"

    return "jd_suggestions"
