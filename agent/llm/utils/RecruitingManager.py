from typing import List

from langchain_community.document_loaders import TextLoader
from langchain_core.output_parsers import PydanticOutputParser
from langchain_core.prompts import ChatPromptTemplate, PromptTemplate
from langchain_ollama import ChatOllama

from agent.graph.consts import LLM
from agent.graph.tools import send_mail_tool
from agent.llm.models.CandidateSummary import CandidateList
from agent.llm.models.JobListing import JobListing
from agent.llm.prompts import (
    CHANGE_JOB_DESCRIPTION_PROMPT,
    CREATE_JOB_DESCRIPTION_PROMPT,
    CREATE_POST_LISTING_DATA_PROMPT,
    DRAFT_EMAIL_INTERVIEW_INVITATION,
    REVIEW_RESUMES_PROMPT,
    TWEAK_JOB_DESCRIPTION_PROMPT,
)


class RecruitingManager:
    """
    Represents the llm logic.

    Manages LLM requests.

    Attributes:
        llm (ChatOllama): ChatOllama instance.
        JobListingParser (PydanticOutputParser): PydanticOutputParser instance.
    """

    def __init__(self):
        self.llm = ChatOllama(temperature=0, model=LLM)
        self.tools = [send_mail_tool]
        self.JobListingParser = PydanticOutputParser(pydantic_object=JobListing)

    def create_job_description(self, position: str) -> str:
        """
        Creates a job description.

        Args:
            position (str): Position of the job description.

        Returns:
            str: Created job description.
        """

        loader = TextLoader("companyinfo.txt", encoding="utf-8")
        docs = loader.load()
        company_context = docs[0].page_content

        prompt = PromptTemplate.from_template(template=CREATE_JOB_DESCRIPTION_PROMPT)

        chain = prompt | self.llm

        response = chain.invoke(
            {"position": position, "company_context": company_context}
        )

        return response.content

    def change_job_description(self, jd: str, suggestions: str) -> str:
        """
        Changes a job description.

        Args:
            jd (str): Job description that needs to be changed.
            suggestions (str): Suggestions from user.

        Returns:
            str: Changed job description.
        """

        prompt = PromptTemplate.from_template(template=CHANGE_JOB_DESCRIPTION_PROMPT)

        chain = prompt | self.llm

        response = chain.invoke({"jd": jd, "suggestions": suggestions})

        return response.content

    def create_post_listing_data(self, jd: str) -> JobListing:
        """
        Changes a job description.

        Args:
            jd (str): job description that needs to create post listing data for.

        Returns:
            JobListing (str): JobListing instance.
        """

        prompt = ChatPromptTemplate.from_template(
            template=CREATE_POST_LISTING_DATA_PROMPT
        )

        structured_llm = self.llm.with_structured_output(JobListing)

        chain = prompt | structured_llm

        response = chain.invoke(
            {
                "jd": jd,
                "format_instruction": self.JobListingParser.get_format_instructions(),
            }
        )

        return response.model_dump_json(indent=2)

    def tweak_job_description(self, jd: str, post_listing: JobListing) -> str:
        """
        Tweaks a job description.

        Args:
            jd (str): job description that needs to tweak job description for.
            post_listing (JobListing): JobListing instance.

        Returns:
            str: formatted JSON.
        """

        prompt = ChatPromptTemplate.from_template(template=TWEAK_JOB_DESCRIPTION_PROMPT)

        structured_llm = self.llm.with_structured_output(JobListing)

        chain = prompt | structured_llm

        response = chain.invoke(
            {
                "jd": jd,
                "post_listing": post_listing,
                "format_instruction": self.JobListingParser.get_format_instructions(),
            }
        )

        return response.model_dump_json(indent=2)

    def review_resumes(self, resumes: List[str], jd: str) -> List[str]:
        """
        Review resumes.

        Args:
            resumes (List[str]): List of resumes that need to be reviewed.
            jd (str): job description that used to review resumes.

        Returns:
            List[str]: List of string.
        """

        prompt = PromptTemplate.from_template(template=REVIEW_RESUMES_PROMPT)

        chain = prompt | self.llm

        response = chain.invoke({"jd": jd, "resumes": resumes})

        return response.content.splitlines()

    def generate_and_send_email_interview_invitation(
        self, content: list, par_variables: dict
    ):
        """
        Generate and send email interview invitation.

        Args:
            content (str): Current content.
            par_variables (dict): Partial variables of the template.
        Returns:
            dict: state.
        """

        llm_with_tools = self.llm.bind_tools(self.tools)

        print(f"--- Gmail agent processing with llm tools: {llm_with_tools} ---")

        # Use the last user message as input
        messages = content if content else []
        print(f"--- Gmail agent processing current messages: {messages} ---")
        if not messages:
            print("--- Fallback to default prompt ---")

            loader = TextLoader("companyinfo.txt", encoding="utf-8")
            docs = loader.load()
            company_context = docs[0].page_content

            # Fallback to default prompt if no messages
            prompt_str = DRAFT_EMAIL_INTERVIEW_INVITATION.format(
                position=par_variables["position"],
                jd=par_variables["jd"],
                candidate=par_variables["candidate"],
                time_slot=par_variables["time_slot"],
                date=par_variables["date"],
                company_context=company_context,
            )

            messages = [{"role": "user", "content": prompt_str}]

        return llm_with_tools.invoke(messages)


    def score_candidates(self, candidates: CandidateList) -> List[str]:
        """
        Review resumes.

        Args:
            resumes (List[str]): List of resumes that need to be reviewed.
            jd (str): job description that used to review resumes.

        Returns:
            List[str]: List of string.
        """

        prompt = PromptTemplate.from_template(template=SCORE_CANDIDATES_PROMPT)

        chain = prompt | self.llm

        response = chain.invoke({"jd": jd, "resumes": resumes})

        return response.content.splitlines()
