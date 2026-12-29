import json
import sqlite3
import time
import uuid

from dotenv import find_dotenv, load_dotenv
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph import StateGraph
from langgraph.types import Command, interrupt

from agent.graph.consts import NODE_NAME_TO_INTERRUPT_MESSAGE
from agent.graph.state import JobGraphState
from agent.llm.utils.RecruitingManager import RecruitingManager
from agent.system_init import init_db
from domain.job.model.job import Job
from domain.job.repository.job import JobRepository
from agent.system_init import populate_applications_for

from .jobGraphInfo import JobGraphInfo
from .parentGraph import ParentGraph

load_dotenv(find_dotenv())


class JobGraph(ParentGraph):
    """
    Represents the graph orchestrator.

    Manages building graph nodes and edges, routing to nodes, defining checkpointer , and draw graph.

    Attributes:
        recruiting_manager (RecruitingManager): RecruitingManager instance.
        db_connection (sqlite3): Sqlite DB instance.
        memory_saver (SqliteSaver): SqliteSaver instance for checkpointer.
        job_repo (JobRepository): JobRepository instance.
        graph (CompiledStateGraph): CompiledStateGraph instance.
    """

    def __init__(self):
        super().__init__()
        self.graph_info = JobGraphInfo()
        self.graph = self._build_graph()
        init_db()

    @staticmethod
    def get_position(state):
        """
        Get position from current state.

        Args:
            state: Current state.

        Returns:
            dict: {"status": "received_position"}
        """
        print(f"--- Received position: {state['position']} ---")

        return {"status": "received_position"}

    def make_jd(self, state):
        """
        Make job description.

        Args:
            state: Current state.
        Returns:
            dict: {"jd": "", "jd_suggestions": "", "status": "jd_created"}
        """

        suggestion = state.get("jd_suggestions", "")

        print("* " * 22)
        print("Making Job description...")
        print("* " * 22)

        if suggestion == "":
            print(f"--- Entering JD creation for First Time... ---")
            state["jd"] = self.recruiting_manager.create_job_description(
                state["position"]
            )
        else:
            print(f"--- Entering JD modification with suggestions: {suggestion}... ---")
            state["jd"] = self.recruiting_manager.change_job_description(
                state["jd"], suggestion
            )
            print(f"--- Modified JD: {state['jd']} ---")

        jd = state["jd"]

        return {"jd": jd, "jd_suggestions": suggestion, "status": "jd_created"}

    @staticmethod
    def approve_jd(state):
        """
        Approve job description.

        Args:
            state: Job to update.
        Returns:
            dict: {"status": "", "jd_approved": state["jd_approved"]}
        """

        print("* " * 22)
        print("Approving JD...")
        print("* " * 22)

        print(f"Job description: {state['jd']}")

        # The key 'jd_approval_decision' will be set when the graph is resumed
        decision = interrupt("Waiting for JD approval ('yes' or 'no').")

        # Graph resumed with a decision. Process it.
        state["jd_approved"] = True if decision == "yes" else False

        print(f"--- JD approval decision received: {decision} ---")

        # Clear the decision from state for the next graph run, if applicable
        # This dictionary is what the graph expects as the node's output.
        return {"status": "jd_approved", "jd_approved": state["jd_approved"]}

    def create_job_posting_data(self, state):
        """
        Create job posting data.

        Args:
            state: Job to update.
        Returns:
            dict: {"job_post_json": ""}
        """

        print("* " * 22)
        print("Creating job posting data...")
        print("* " * 22)

        job_post_json = self.recruiting_manager.create_post_listing_data(state["jd"])

        print(f"--- Created Job Posting Data: {job_post_json} ---")

        return {"job_post_json": job_post_json}

    @staticmethod
    def jd_suggestions(state):
        """
        Suggest job description.

        Args:
            state: Current state.
        Returns:
            dict: {"jd_suggestions": ""}
        """

        suggestions = interrupt("Type any suggestions: ")

        print("* " * 22)
        print(f"JD suggestions: {suggestions}...")
        print("* " * 22)

        return {"jd_suggestions": suggestions}

    def post_job(self, state):
        """
        Post a job.

        Args:
            state: Job to update.
        Returns:
            dict: {"status": "job_posted", "job": state['job']}
        """

        print("* " * 22)
        print("Posting job...")
        print("* " * 22)

        job_post_json = json.loads(state["job_post_json"])
        job = Job.from_dict(job_post_json)
        state["job"] = self.job_repo.create(job)  # Save created job to state

        populate_applications_for(state["job"].id)

        print("--- sleeping... ---")

        time.sleep(100)

        return {"status": "job_posted", "job": state["job"]}

    def _build_graph(self):
        memory = self.memory_saver

        graphBuilder = StateGraph(JobGraphState)

        # Add nodes.
        self.add_nodes(graphBuilder)

        # Add edges.
        self.add_edges(graphBuilder)

        # Add conditional edges.
        self.add_conditional_edge(graphBuilder)

        return graphBuilder.compile(checkpointer=memory)

if __name__ == "__main__":
    hr_graph = JobGraph()
    initial_state = {"position": "Senior software engineer."}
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
