CREATE_JOB_DESCRIPTION_PROMPT = """
You are an HR assistant. \n
Write a job description for the position: {position}. \n 
Context about company can be taken from: {company_context}.
"""

CHANGE_JOB_DESCRIPTION_PROMPT = """
You are an HR assistant. \n
Modify the following job description based on these suggestions: {suggestions}. \n 
Job Description: {jd}.
"""

CREATE_POST_LISTING_DATA_PROMPT = """
You are an HR assistant. \n
Extract the job listing details from the following job description: {jd} \n 
Return the details in a structured format. \n 
{format_instruction}
"""

TWEAK_JOB_DESCRIPTION_PROMPT = """
You are an HR assistant. \n 
The job description is not attracting enough candidates. \n 
Make slight modifications to improve its appeal. \n
Job Description: {jd}. \n
previous Job Listing: {post_listing}. \n
Return the details in a structured format following the instructions below: \n 
{format_instruction}
"""

REVIEW_RESUMES_PROMPT = """
You are an HR assistant. 
Review the following resumes against the job description: {jd}. \n
Resumes: {resumes}. \n
Return a list of the most suitable candidates.
"""

DRAFT_EMAIL_INTERVIEW_INVITATION = """
Based on the given company information: {company_context},
draft an email to {candidate}
sending him an interview invitation email scheduled 
on {date} at {time_slot} 
for the position {position} 
and this job description {jd} 
and complete the Hiring process.
"""
