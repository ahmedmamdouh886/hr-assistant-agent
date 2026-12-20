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
    REVIEW_RESUMES_PROMPT,
    GENERATE_OFFER_LETTER_PROMPT
)

class RecruitingManager:
    def __init__(self):
        self.llm = ChatOllama(temperature = 0, model = LLM)
        self.JobListingParser = PydanticOutputParser(pydantic_object = JobListing)

    def create_job_description(self, position: str) -> str:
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
        prompt = PromptTemplate.from_template(
            REVIEW_RESUMES_PROMPT
        )

        chain = prompt | self.llm

        response = chain.invoke({
            "jd": jd,
            "resumes": resumes
        })

        return response.content.splitlines()

    def generate_offer_letter(self, candidate_name: str, position: str, details: str) -> str:
        prompt = PromptTemplate.from_template(
            GENERATE_OFFER_LETTER_PROMPT
        )

        chain = prompt | self.llm

        response = chain.invoke({
            "candidate_name": candidate_name,
            "position": position,
            "details": details
        })

        return response.content
