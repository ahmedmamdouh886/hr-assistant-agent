import uuid

from dotenv import find_dotenv, load_dotenv
from langgraph.graph import END, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.prebuilt import ToolNode, tools_condition
from langgraph.types import Command, interrupt

from agent.graph.consts import NODE_NAME_TO_INTERRUPT_MESSAGE
from agent.graph.state import ResumeEvaluationState
from agent.graph.tools import send_mail_tool
from agent.llm.rag import PDFRAGPipeline
from domain.application.repository.application import ApplicationRepository
from domain.timeSlots.repository.time_slot import TimeSlotRepository

from .parentGraph import ParentGraph
from .resumeEvaluationGraphInfo import ResumeEvaluationGraphInfo

load_dotenv(find_dotenv())


class ResumeEvaluationGraph(ParentGraph):
    """
    Represents the graph orchestrator.

    Manages building graph nodes and edges, routing to nodes, defining tools and checkpointer, and draw graph.

    Attributes:
        tools (list): graph tools.
        job_application_repo (ApplicationRepository): ApplicationRepository instance.
        time_slot_repo (TimeSlotRepository): TimeSlotRepository instance.
        graph_info (ResumeEvaluationGraphInfo): CompiledStateGraph instance.
        graph (CompiledStateGraph): CompiledStateGraph instance.
    """

    def __init__(self):
        super().__init__()
        self.tools = [send_mail_tool]
        self.job_application_repo = ApplicationRepository(self.db_connection)
        self.time_slot_repo = TimeSlotRepository(self.db_connection)
        self.graph_info = ResumeEvaluationGraphInfo()

        self.graph = self._build_graph()

    def review_resume(self, state):
        """
        Review job resumes.

        Args:
            state: Current state.
        Returns:
            dict: {"jd": "", "suggested_candidate_data": ""}
        """

        print("* " * 22)
        print("Reviewing resumes...")
        print("* " * 22)

        print(f"--- Fetching resumes for Job ID: {state['job_id']} ---")

        job = self.job_repo.find_by_job_id(state["job_id"])

        if not job:
            raise RuntimeError(f"No job found for Job id: {state['job_id']}")

        resumes = self.job_application_repo.list_resumes_by_job_id(job.id)

        if not resumes:
            raise RuntimeError(f"No applications found for Job id: {state['job_id']}")

        print(f"--- Resumes found: {resumes} ---")

        # Initialize RAG pipeline
        rag = PDFRAGPipeline()
        candidates = rag.full_run(
            resumes, f"{job.description} \n \n {job.requirements}"
        )
        state["suggested_candidate_data"] = candidates

        print(f"---  Selected Candidate: {state['suggested_candidate_data']} ---")
        print("---  Reviewed resumes. Moving to selection. ---")

        return {
            "jd": job.description,
            "suggested_candidate_data": state["suggested_candidate_data"],
        }

    def select_candidate(self, state):
        """
        Select a candidate.

        Args:
            state: Current state.
        Returns:
            dict: {"selected_candidate_email": ""}
        """

        print("* " * 22)
        print("Selecting a candidate...")
        print("* " * 22)

        candidate_email = interrupt(
            f"Please select a candidate email from the following listed ones: {state['suggested_candidate_data']}"
        )

        print(f"--- Candidate selection id received: {candidate_email} ---")

        return {"selected_candidate_email": candidate_email}

    def schedule_interview(self, state):
        """
        Schedule an interview.

        Args:
            state: Current state.
        Returns:
            dict: {"selected_interview_date": "", "selected_interview_time_slot": ""}
        """

        print("* " * 22)
        print("Scheduling interviews....")
        print("* " * 22)

        available_time_slots = self.time_slot_repo.list_available_time_slots()

        selected_interview_time_slot_id = interrupt(
            f"Please select a time slot id from the following available ones: {available_time_slots}"
        )

        select_time_slot = self.time_slot_repo.find_by(selected_interview_time_slot_id)

        return {
            "selected_interview_date": select_time_slot["date"],
            "selected_interview_time_slot": select_time_slot["time"],
        }

    def gmail_agent(self, state):
        """
        Generate and send email interview invitation.

        Args:
            state: Current state.
        Returns:
            dict: state.
        """

        print("* " * 22)
        print("Preparing interview invitation...")
        print("* " * 22)

        candidate = self.job_application_repo.find_by_email(
            state["selected_candidate_email"]
        )

        if not candidate:
            raise RuntimeError(
                f"No Candidate found for email: {state['selected_candidate_email']}"
            )

        print(f"Sending email interview invitation to candidate {candidate}...")

        messages = state.get("messages", [])
        response = self.recruiting_manager.generate_and_send_email_interview_invitation(
            messages,
            {
                "position": state.get("position", ""),
                "jd": state.get("jd", ""),
                "candidate": candidate.email,
                "time_slot": state["selected_interview_time_slot"],
                "date": state["selected_interview_date"],
            },
        )

        print("Gmail agent result:", response)

        state = dict(state)
        state["messages"] = messages + [response]

        print(f"Gmail agent processing new messages: {state['messages']}")

        return state

    def _build_graph(self):
        memory = self.memory_saver

        graphBuilder = StateGraph(ResumeEvaluationState)

        # Add nodes.
        self.add_nodes(graphBuilder)

        graphBuilder.add_node("tools", ToolNode(self.tools))

        # Add edges.
        self.add_edges(graphBuilder)

        graphBuilder.add_edge("tools", END)

        # Add conditional edges.
        # Routes to "tools" if tool calls exist
        graphBuilder.add_conditional_edges("gmail_agent", tools_condition)

        return graphBuilder.compile(checkpointer=memory)


if __name__ == "__main__":
    hr_graph = ResumeEvaluationGraph()

    job_id = input("Enter the job id: ")

    initial_state = {"position": "Senior software engineer.", "job_id": job_id}
    thread_id = f"thread_{uuid.uuid4()}"

    print("----------------- Starting Graph Execution ------------------")

    # Start the first run
    hr_graph.draw_graph()

    configuration = {"configurable": {"thread_id": thread_id}}

    current_result = hr_graph.run(initial_state, configuration)

    print("\n ---------------- Initial Run Result ----------------")

    # The main loop to handle interruptions
    while "__interrupt__" in current_result:
        # The key '__interrupt__' often contains the name of the node that interrupted
        interruption_node = current_result["__interrupt__"]

        print(
            f"\n --------------- Graph Interrupted at '{interruption_node}'. Resuming with approval. -----------------"
        )

        # --- Handle Specific Interruption Logic ---

        # Fetch the current state snapshot
        state_snapshot = hr_graph.graph.get_state(configuration)

        # state_snapshot.next is a tuple of paused/next node names, e.g. ('human_review',)
        interruption_node = state_snapshot.next[0]
        prompt = f"Approve action for '{interruption_node}' (yes/no): "
        if interruption_node in NODE_NAME_TO_INTERRUPT_MESSAGE:
            prompt = NODE_NAME_TO_INTERRUPT_MESSAGE[interruption_node]

        # Get the user input
        decision = input(prompt)

        print(f"User decision: {decision}")

        # The 'resume' argument is the positional argument for the state update,
        # which is what the next node will process.
        approval_command = Command(resume=decision)

        # 2. Call graph.invoke with the Command object to continue execution
        print(
            f"\n -------------- Resuming Graph execution from '{interruption_node}' with decision: '{decision}' ----------------"
        )

        current_result = hr_graph.graph.invoke(approval_command, config=configuration)

        print("\n ---------------- Run Result after Resume -----------------")

        print(current_result)
