from langchain_core.output_parsers import PydanticOutputParser
from langchain_ollama import ChatOllama
from langchain_core.prompts import PromptTemplate
from langchain_core.prompts import ChatPromptTemplate
from agent.llm.models.JobListing import JobListing
from langchain_community.document_loaders import TextLoader
from typing import List
from agent.graph.consts import LLM
from agent.llm.prompts import (
    CREATE_JOB_DESCRIPTION_PROMPT,
    CHANGE_JOB_DESCRIPTION_PROMPT,
    CREATE_POST_LISTING_DATA_PROMPT,
    TWEAK_JOB_DESCRIPTION_PROMPT,
    REVIEW_RESUMES_PROMPT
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
        self.llm = ChatOllama(temperature = 0, model = LLM)
        self.JobListingParser = PydanticOutputParser(pydantic_object = JobListing)

    def create_job_description(self, position: str) -> str:
        """
        Creates a job description.

        Args:
            position (str): Position of the job description.

        Returns:
            str: Created job description.
        """

        loader = TextLoader("companyinfo.txt" ,encoding='utf-8')
        docs = loader.load()
        company_context = docs[0].page_content

        prompt = PromptTemplate.from_template(
            CREATE_JOB_DESCRIPTION_PROMPT
        )

        chain = prompt | self.llm

        response = chain.invoke({
            "position": position,
            "company_context": company_context
        })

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

        prompt = PromptTemplate.from_template(
            CHANGE_JOB_DESCRIPTION_PROMPT
        )

        chain = prompt | self.llm

        response = chain.invoke({
            "jd": jd,
            "suggestions": suggestions
        })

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
            template = CREATE_POST_LISTING_DATA_PROMPT
        )

        structured_llm = self.llm.with_structured_output(JobListing)

        chain = prompt | structured_llm

        response = chain.invoke({
            "jd": jd,
            "format_instruction": self.JobListingParser.get_format_instructions()
        })

        return response.model_dump_json(indent = 2)

    def tweak_job_description(self, jd: str, post_listing: JobListing) -> str:
        """
        Tweaks a job description.

        Args:
            jd (str): job description that needs to tweak job description for.
            post_listing (JobListing): JobListing instance.

        Returns:
            str: formatted JSON.
        """

        prompt = ChatPromptTemplate.from_template(
            template = TWEAK_JOB_DESCRIPTION_PROMPT
        )

        structured_llm = self.llm.with_structured_output(JobListing)

        chain = prompt | structured_llm

        response = chain.invoke({
            "jd": jd,
            "post_listing": post_listing,
            "format_instruction": self.JobListingParser.get_format_instructions()
        })

        return response.model_dump_json(indent = 2)

    def review_resumes(self, resumes: List[str], jd: str) -> List[str]:
        """
        Review resumes.

        Args:
            resumes (List[str]): List of resumes that need to be reviewed.
            jd (str): job description that used to review resumes.

        Returns:
            List[str]: List of string.
        """

        prompt = PromptTemplate.from_template(
            REVIEW_RESUMES_PROMPT
        )

        chain = prompt | self.llm

        response = chain.invoke({
            "jd": jd,
            "resumes": resumes
        })

        return response.content.splitlines()
