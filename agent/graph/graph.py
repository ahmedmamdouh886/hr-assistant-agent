from agent.graph.state import HRRecruitingState
from langgraph.types import interrupt, Command
from langsmith import traceable
from langgraph.graph import StateGraph, START, END
from agent.graph.tools import send_mail
from agent.llm.utils.RecruitingManager import RecruitingManager
from langgraph.prebuilt import ToolNode, tools_condition
from langgraph.checkpoint.sqlite import SqliteSaver
from dbModels.Job import Job
from langchain_core.tools import tool
from langchain_ollama import ChatOllama
from agent.llm.rag import PDFRAGPipeline
from agent.graph.consts import NODE_NAME_TO_INTERRUPT_MESSAGE

from ast import List
import sqlite3
import json
import time

from dotenv import load_dotenv, find_dotenv

load_dotenv(find_dotenv())

class HRRecruitingGraph:
    """
    Represents the graph orchestrator.

    Manages building graph nodes and edges, routing to nodes, defining tools and checkpointer , and draw graph.

    Attributes:
        tools (list): graph tools.
        recruiting_manager (RecruitingManager): RecruitingManager instance.
        db_connection (sqlite3): Sqlite DB instance.
        memory_saver (SqliteSaver): SqliteSaver instance for checkpointer.
        graph (CompiledStateGraph): CompiledStateGraph instance.
    """

    def __init__(self):
        self.tools = [self.send_mail]
        self.recruiting_manager = RecruitingManager()
        # By default, Python's sqlite3 module raises a ProgrammingError if you try to use a connection object in a different thread than the one that created it.
        # Setting check_same_thread to False bypasses that check.
        self.db_connection = sqlite3.connect(database = "checkpoints.sqlite", check_same_thread = False)
        self.memory_saver = SqliteSaver(conn = self.db_connection)
        self.graph = self._build_graph()
        self._init_db()

    def _init_db(self):
        """
        Init database.
        """

        db_connection = self.db_connection

        with db_connection:  # commits on success, rolls back on error
            db_connection.execute("""
                CREATE TABLE IF NOT EXISTS jobs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT,
                    company TEXT,
                    location TEXT,
                    type TEXT,
                    salary TEXT,
                    description TEXT,
                    requirements TEXT
                )
            """)

            db_connection.execute("""
                CREATE TABLE IF NOT EXISTS applications (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    job_id INTEGER NOT NULL,
                    name TEXT NOT NULL,
                    email TEXT NOT NULL,
                    phone TEXT,
                    resume_url TEXT
                )
            """)

            db_connection.execute("""
                CREATE TABLE IF NOT EXISTS time_slots (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    date TEXT NOT NULL,
                    time TEXT NOT NULL,
                    is_available INTEGER NOT NULL DEFAULT 1
                )
            """)

            self._clear_and_populate_time_slots()

    def _clear_and_populate_time_slots(self):
        time_slots = [
            ("05/01/2027", "08 AM"), ("05/01/2027", "08:30 AM"), ("05/01/2027", "09:00 AM"),
            ("06/01/2027", "09:30 AM"), ("06/01/2027", "10:00 AM"), ("06/01/2027", "10:30 AM"),
            ("07/01/2027", "11:00 AM"), ("07/01/2027", "11:30 AM"), ("07/01/2027", "12:00 PM")
        ]

        db_connection = self.db_connection
        with db_connection:  # commit/rollback handled for you
            db_connection.execute("""
                DELETE FROM time_slots;
            """)

            for time_slot in time_slots:
                db_connection.execute(
                    """
                    INSERT INTO time_slots (date, time, is_available)
                    VALUES (?, ?, ?)
                    """,
                    (time_slot[0], time_slot[1], 1),
                )


    def _create_job(self, job: Job) -> Job:
        """
        Creates a job in the database.

        Args:
            job (Job): Job to create.

        Returns:
            Job: Created job.
        """

        db_connection = self.db_connection

        with db_connection:  # commit/rollback handled for you
            cursor = db_connection.execute(
                """
                INSERT INTO jobs (title, company, location, type, salary, description, requirements)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (job.title, job.company, job.location,
                 job.type, job.salary, job.description,
                 ", ".join(job.requirements if job.requirements is not None else "")),
            )

            job_id = cursor.lastrowid

        db_connection.row_factory = sqlite3.Row
        cursor = db_connection.cursor()

        row = cursor.execute(
            "SELECT * FROM jobs WHERE id = ?", (job_id,)
        ).fetchone()

        if row is None:
            raise RuntimeError(f"Job {job_id} was inserted but could not be read back")

        return Job.from_dict(dict(row))

    def _get_resume_paths_by_job_id(self, job_id: int):
        """
        Gets the resume paths by job id.

        Args:
            job_id (int): Job id.

        Returns:
            List[dict]: List of resume paths.
        """

        print("--- Getting resume paths by job id ---")

        cursor = self.db_connection.cursor()

        cursor = cursor.execute(
            "SELECT id, resume_url FROM applications WHERE job_id = ?", (job_id,)
        )

        rows = cursor.fetchall()

        return [dict(row) for row in rows]

    def update_job(self, job: Job) -> Job:
        """
        Updates a job in the database.

        Args:
            job (Job): Job to update.
        Returns:
            Job: Updated job.
        """

        if job.id is None:
            raise Exception("Failed to update: Job id is null")

        cursor = self.db_connection.cursor()

        cursor = cursor.execute("""
            UPDATE jobs SET title = ?, company = ?, location = ?, type = ?, salary = ?, description = ?, requirements = ? WHERE id = ?
        """, (job.id,))

        self.db_connection.commit()

        if cursor.rowcount != 1:
            raise Exception("Failed to update job: No data returned")

        return Job.from_dict(cursor.fetchone())

    @tool
    def send_mail(subject: str, body: str, receiver_email: str):
        """
        Send an email using Gmail's SMTP server with enhanced error handling and logging.

        Args:
            subject (str): Subject of the email.
            body (str): Body content of the email.
            receiver_email (str): Recipient's email address.

        Returns:
            str: Success or error message with detailed information.
        """

        print("--- Sending email tool. ---")

        return send_mail(subject, body, receiver_email)

    @staticmethod
    def get_position(state):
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

        suggestion = state.get('jd_suggestions', '')

        print("* " * 22)
        print("Making Job description...")
        print("* " * 22)

        if suggestion == "":
            print(f"--- Entering JD creation for First Time... ---")
            state['jd'] = self.recruiting_manager.create_job_description(state['position'])
        else:
            print(f"--- Entering JD modification with suggestions: {suggestion}... ---")
            state['jd'] = self.recruiting_manager.change_job_description(state['jd'], suggestion)
            print(f"--- Modified JD: {state['jd']} ---")

        jd = state['jd']

        return {"jd": jd, "jd_suggestions": suggestion, "status": "jd_created"}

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

        job_post_json = self.recruiting_manager.create_post_listing_data(state['jd'])

        print(f"--- Created Job Posting Data: {job_post_json} ---")

        return {"job_post_json": job_post_json}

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

        job_post_json = json.loads(state['job_post_json'])
        job = Job.from_dict(job_post_json)
        state['job'] = self._create_job(job)  # Save created job to state

        print("--- sleeping... ---")

        time.sleep(100)

        return {"status": "job_posted", "job": state['job']}


    @staticmethod
    def check_application_threshold_node(state):
        """
        Check application threshold.

        Args:
            state: Current state.
        Returns:
            dict: {"application_threshold": "", "current_number_of_application": ""}
        """

        print("* " * 22)
        print("Checking application threshold...")
        print("* " * 22)

        threshold = 5
        current_app_count = 6

        print(f"--- Application threshold set to: {threshold}. Current count: {current_app_count} ---")

        return {
            'application_threshold': threshold,
            'current_number_of_application': current_app_count
        }

    def tweak_job_post(self, state):
        """
        Tweak a job description.

        Args:
            state: Current state.
        Returns:
            dict: {"job_post_json": ""}
        """

        print("* " * 22)
        print("Tweaking job post...")
        print("* " * 22)

        print("--- In tweak job post node ---")
        print("--- Since we are not getting enough applications, tweaking the Job Posting slightly. ---")

        new_posting = self.recruiting_manager.tweak_job_description(state['jd'], state['job_post_json'])

        print(f"Tweaked Job Posting Data: {new_posting}")

        return {"job_post_json": new_posting}


    def review_resume(self, state):
        """
        Review a resume.

        Args:
            state: Current state.
        Returns:
            dict: {"status": "resume_reviewed", "selected_candidate_data": ""}
        """

        print("* " * 22)
        print("Reviewing resumes...")
        print("* " * 22)

        print(f"--- Fetching resumes for Job ID: {state['job'].id} ---")

        self._populate_applications_for(state['job'].id)

        resumes = self._get_resume_paths_by_job_id(state['job'].id)

        if not resumes:
            raise RuntimeError(f"No applications found for Job id: {state['job'].id}")

        print(f"--- Resumes found: {resumes} ---")

        # Initialize RAG pipeline
        rag = PDFRAGPipeline()
        candidate_summary = rag.full_run(resumes, state['jd'])
        state['selected_candidate_data'] = candidate_summary

        print(f"---  Selected Candidate: {state['selected_candidate_data']} ---")
        print("---  Reviewed resumes. Moving to selection. ---")

        return {"status": "resume_reviewed", "selected_candidate_data": state['selected_candidate_data']}


    def _populate_applications_for(self, job_id: int):
        """
        Populate applications for a job.

        Args:
            job_id: Job id in the DB.
        """

        print(f"--- Populating applications for job:  {job_id} ---")

        db_connection = self.db_connection

        resumes = [
            {'name': 'Ahmed Mamdouh', 'email': 'amamdouhdeveloper@gmail.com', 'phone': '+201011111111', 'resume_url': 'https://drive.google.com/uc?export=download&id=1SAUCtK_FC0jHa14LyIDeGiH9ZJvf2L5W'},
            {'name': 'Sohail Rashid', 'email': 'sohilrashid22@gmail.com', 'phone': '+201155555555', 'resume_url': 'https://drive.google.com/uc?export=download&id=1KH_4AJrvPtG_ZEFNGP0hWzLugzAMOXaK'}
        ]

        with db_connection:  # commit/rollback handled for you
            cursor = db_connection.cursor()

            for resume in resumes:
                cursor.execute(
                    """
                    INSERT INTO applications (name, job_id, email, phone, resume_url)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (resume['name'], job_id, resume['email'], resume['phone'], resume['resume_url']),
                )


    @staticmethod
    def approve_shortlisted_candidates(state):
        """
        Approve shortlisted candidates.

        Args:
            state: Current state.
        Returns:
            dict: {"schedule_interview": ""}
        """

        print("* " * 22)
        print("Approving Candidates...")
        print("* " * 22)

        decision = interrupt("Waiting for candidate selection approval and to proceed with interview.")

        # Graph resumed with a decision. Process it.
        if decision == "yes":
            state["schedule_interview"] = True
        else:
            state["schedule_interview"] = False

        print(f"--- Candidate selection decision received: {decision} ---")

        # Clear the decision from state for the next graph run, if applicable
        # This dictionary is what the graph expects as the node's output.
        return {"schedule_interview": state["schedule_interview"]}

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

        db_connection = self.db_connection
        db_connection.row_factory = sqlite3.Row
        cursor = db_connection.cursor()

        rows = cursor.execute(
            "SELECT id, date, time FROM time_slots WHERE is_available = 1",
        ).fetchall()

        available_time_slots = [dict(row) for row in rows]

        selected_interview_time_slot_id = interrupt(f"Please select a time slot id from the following available ones: {available_time_slots}")

        select_time_slot = cursor.execute(
            "SELECT id, date, time FROM time_slots WHERE is_available = 1 AND id = ?",
            (selected_interview_time_slot_id,)
        ).fetchone()

        return {"selected_interview_date": select_time_slot["date"], "selected_interview_time_slot": select_time_slot["time"]}

    def gmail_agent(self, state):
        """
        Schedule an interview.

        Args:
            state: Current state.
        Returns:
            dict: state.
        """

        print("* " * 22)
        print("Preparing interview invitation...")
        print("* " * 22)

        tool_model = ChatOllama(model="qwen3:8b")
        llm_with_tools = tool_model.bind_tools(self.tools)

        print(f"--- Gmail agent processing with llm tools: {llm_with_tools} ---")

        # Use the last user message as input
        messages = state.get("messages", [])
        print(f"--- Gmail agent processing current messages: {messages} ---")
        if not messages:
            print("--- Fallback to default prompt ---")

            # Fallback to default prompt if no messages
            prompt_str = "Draft an email to {candidate} \n sending him an interview invitation email scheduled on {date} at {time_slot} for the position {position} and this job description {jd} and complete the Hiring process.".format(
                position=state.get('position', ''),
                jd=state.get('jd', ''),
                candidate=state['selected_candidate_data'],
                time_slot=state['selected_interview_time_slot'],
                date=state['selected_interview_date'],
            )

            messages = [{"role": "user", "content": prompt_str}]

        response = llm_with_tools.invoke(messages)

        print("Gmail agent result:", response)

        state = dict(state)
        state["messages"] = messages + [response]

        print(f"Gmail agent processing new messages: {state['messages']}")

        return state

    @staticmethod
    def route_jd_approval(state: HRRecruitingState) -> str:
        if state["jd_approved"]:
            return "create_job_posting_data"

        return "jd_suggestions"

    @staticmethod
    def route_interview_schedule(state: HRRecruitingState) -> str:
        print("* " * 22)
        print(f"Routing based on interview scheduling decision: {state['schedule_interview']}")
        print("* " * 22)

        if state["schedule_interview"]:
            return "schedule_interview"

        return "tweak_job_post"

    @staticmethod
    def route_on_threshold(state: HRRecruitingState) -> str:
        print("* " * 22)
        print("Checking application threshold for routing...")
        print("* " * 22)

        current_count = state.get('current_number_of_application', 0)
        threshold = state.get('application_threshold', 0)

        if current_count >= threshold:
            print("Router: Threshold MET. Reviewing.")

            return "review_resume"

        print("Router: Threshold NOT MET. Tweaking.")

        return "tweak_job_post"

    def _build_graph(self):
        memory = self.memory_saver

        graphBuilder = StateGraph(HRRecruitingState)

        # Add Nodes.
        graphBuilder.add_node("get_position", self.get_position)
        graphBuilder.add_node("make_jd", self.make_jd)
        graphBuilder.add_node("approve_jd", self.approve_jd)
        graphBuilder.add_node("jd_suggestions", self.jd_suggestions)
        graphBuilder.add_node("create_job_posting_data", self.create_job_posting_data)
        graphBuilder.add_node("post_job", self.post_job)
        graphBuilder.add_node("tweak_job_post", self.tweak_job_post)
        graphBuilder.add_node("review_resume", self.review_resume)
        graphBuilder.add_node("approve_shortlisted_Candidates", self.approve_shortlisted_candidates)
        graphBuilder.add_node("schedule_interview", self.schedule_interview)
        graphBuilder.add_node("gmail_agent", self.gmail_agent)
        graphBuilder.add_node("tools", ToolNode(self.tools))
        graphBuilder.add_node("check_application_threshold", self.check_application_threshold_node)

        # Add edges.
        graphBuilder.add_edge(START, "get_position")
        graphBuilder.add_edge("get_position", "make_jd")
        graphBuilder.add_edge("make_jd", "approve_jd")
        graphBuilder.add_conditional_edges(
            "approve_jd",
            self.route_jd_approval,
            {
                "create_job_posting_data": "create_job_posting_data",
                "jd_suggestions": "jd_suggestions"
            }
        )
        graphBuilder.add_edge("create_job_posting_data", "post_job")
        graphBuilder.add_edge("jd_suggestions", "make_jd")
        graphBuilder.add_conditional_edges(
            "check_application_threshold",
            self.route_on_threshold,
            {
                "review_resume": "review_resume",
                "tweak_job_post": "tweak_job_post"
            }
        )
        graphBuilder.add_edge("review_resume", "approve_shortlisted_Candidates")
        graphBuilder.add_edge("tweak_job_post", "post_job")
        graphBuilder.add_edge("post_job", "check_application_threshold")
        graphBuilder.add_conditional_edges(
            "approve_shortlisted_Candidates",
            self.route_interview_schedule,
            {
                "schedule_interview": "schedule_interview",
                "tweak_job_post": "tweak_job_post"
            }
        )
        graphBuilder.add_edge("schedule_interview", "gmail_agent")
        graphBuilder.add_conditional_edges("gmail_agent", tools_condition)
        graphBuilder.add_edge("tools", END)
        graphBuilder.add_edge("gmail_agent", END)

        return graphBuilder.compile(checkpointer = memory)

    def draw_graph(self, save_path: str = "graph.png"):
        img_bytes = self.graph.get_graph().draw_mermaid_png()
        with open(save_path, "wb") as f:
            f.write(img_bytes)

        print(f"Graph image saved to {save_path}")

    @traceable
    def run(self, input_data, conf):
        # The invoke method handles whether input_data is a dict (new run) or a Command (resume)
        return self.graph.invoke(input_data, config=conf)


if __name__ == "__main__":
    hr_graph = HRRecruitingGraph()
    initial_state = {"position": "Senior software engineer."}
    thread_id = "thread-1"

    print("----------------- Starting Graph Execution ------------------")

    # Start the first run
    hr_graph.draw_graph()

    configuration = {"configurable": {"thread_id": thread_id}}

    current_result = hr_graph.run(initial_state, configuration)

    print("\n ---------------- Initial Run Result ----------------")

    # The main loop to handle interruptions
    while '__interrupt__' in current_result:
        # The key '__interrupt__' often contains the name of the node that interrupted
        interruption_node = current_result['__interrupt__']

        print(f"\n --------------- Graph Interrupted at '{interruption_node}'. Resuming with approval. -----------------")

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
        approval_command = Command(resume = decision)

        # 2. Call graph.invoke with the Command object to continue execution
        print(f"\n -------------- Resuming Graph execution from '{interruption_node}' with decision: '{decision}' ----------------")

        current_result = hr_graph.graph.invoke(
            approval_command,
            config = configuration
        )

        print("\n ---------------- Run Result after Resume -----------------")

        print(current_result)
