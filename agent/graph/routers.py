from agent.graph.state import HRRecruitingState


def route_jd_approval(state: HRRecruitingState) -> str:
    """
    Routing based on job description approval.

    Args:
        state (HRRecruitingState): Current state.
    return:
        str: create_job_posting_data or jd_suggestions.
    """

    if state["jd_approved"]:
        return "create_job_posting_data"

    return "jd_suggestions"


def route_interview_schedule(state: HRRecruitingState) -> str:
    """
    Routing based on interview scheduling decision.

    Args:
        state (HRRecruitingState): Current state.
    return:
        str: schedule_interview or tweak_job_post.
    """

    print("* " * 22)
    print(
        f"Routing based on interview scheduling decision: {state['schedule_interview']}"
    )
    print("* " * 22)

    if state["schedule_interview"]:
        return "schedule_interview"

    return "tweak_job_post"


def route_on_threshold(state: HRRecruitingState) -> str:
    """
    Routing based on job application threshold.

    Args:
        state (HRRecruitingState): Current state.
    return:
        str: review_resume or tweak_job_post.
    """

    print("* " * 22)
    print("Checking application threshold for routing...")
    print("* " * 22)

    current_count = state.get("current_number_of_application", 0)
    threshold = state.get("application_threshold", 0)

    if current_count >= threshold:
        print("Router: Threshold MET. Reviewing.")

        return "review_resume"

    print("Router: Threshold NOT MET. Tweaking.")

    return "tweak_job_post"
