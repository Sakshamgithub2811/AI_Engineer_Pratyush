import sys
from fastapi import FastAPI
from pathlib import Path
from pypdf import PdfReader
import os
import time
import json
from dotenv import load_dotenv
from groq import Groq
from pydantic import BaseModel, Field
from docx import Document

from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

if sys.stdout.encoding != "utf-8":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

load_dotenv()
my_api_key = os.getenv("GROQ_API_KEY")
if not my_api_key:
    raise ValueError("API key kaha hai bhai")

client = Groq(api_key=my_api_key)
model = "openai/gpt-oss-120b"

class ChatRequest(BaseModel):
    question: str

class Experience(BaseModel):
    company: str | None = None
    role: str | None = None
    duration: str | None = None
    description: str | None = None
    skills_used: list[str] = []

class Resume(BaseModel):
    name: str | None = None
    email: str | None = None
    phone: str | None = None

    total_experience_years: float | None = None

    skills: list[str] = []
    experiences: list[Experience] = []
    education: list[str] = []
    projects: list[str] = []
    certifications: list[str] = []

resume_schema = Resume.model_json_schema()

def ask_candidate(question:str, resume:Resume):

    system_prompt = f"""
You are an AI assistant representing a job candidate.

Below is everything you know about the candidate.

{resume.model_dump_json(indent=2)}

Rules:

1. Answer only using this information.

2. Never hallucinate.

3. If information is unavailable,
say

"I don't have enough information to answer that."

4. Be professional.

5. Answer as if HR is interviewing this candidate.
"""

    response = client.chat.completions.create(

        model=model,

        messages=[

            {
                "role":"system",
                "content":system_prompt
            },

            {
                "role":"user",
                "content":question
            }

        ]

    )

    return response.choices[0].message.content    


def parse_resume(resume_text):
    system_prompt = f"""   
    You are an expert resume parser.

    Extract information from the resume based on its meaning,
    not only based on exact section headings.
    
    Different resumes may use different headings.

    For example:
    - Experience
    - Professional Experience
    - Work History 
    - Employment
    - Internships


    These may all contains relevant experienc.

    Skills may also appear in the skills section, work experince, 
    interships or projects.

    RETURN ONLY VALID JSON MATCHING THIS SCHEMA:
    {resume_schema}

    Important rules:

    1. Do not invent information.
    2. If a value is not available, return null.
    3. If a list has no information, return an empty list.
    4. Include internships inside experiences.
    5. Extract skills mentioned across the entire resume.
    """

    user_prompt = f"""
    Parse the following resume:
    {resume_text}
    """

    message_system={
        "role" : "system",
        "content" : system_prompt
    }

    message_user={
        "role" : "user",
        "content" : user_prompt
    }

    messages=[message_system, message_user]
    response_format={
        "type": "json_object"
    }

    response=client.chat.completions.create(model=model, messages=messages, response_format=response_format)
    raw_output = response.choices[0].message.content
    data = json.loads(raw_output)
    resume = Resume(**data)

    return resume


app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials = True,
    allow_methods=["*"],
    allow_headers=["*"],
)


RESUME_PATH = Path(__file__).parent / "Saksham_resume_A.pdf"
_cached_resume: Resume | None = None

def get_resume() -> Resume:
    global _cached_resume
    if _cached_resume is None:
        resume_text = read_pdf(RESUME_PATH)
        _cached_resume = parse_resume(resume_text)
    return _cached_resume    

#pdf extraction 
def read_pdf(file_path:Path):
    reader = PdfReader(file_path)
    text = ""
    for page in reader.pages:
        page_text = page.extract_text()
        if page_text:
            text += page_text + "\n"
    return text

@app.get("/")
    
def home():
    resume_text = read_pdf(Path(__file__).parent / "Saksham_resume_A.pdf")

    resume = parse_resume(resume_text)

    print(resume.model_dump_json(indent = 2))

    return {
        "message" : "resume parsed"
    }

@app.get("/resume")
def download_resume():
    return FileResponse(
        path=RESUME_PATH,
        media_type="application/pdf",
        filename = "Saksham_resume_A.pdf"
    )    

@app.post("/chat")
def chat(request:ChatRequest):
    resume = get_resume()
    answer=ask_candidate(request.question, resume)
    return {"answer": answer}

FRONTEND_DIR = Path(__file__).parent.parent / "frontend"
if FRONTEND_DIR.exists():
    app.mount("/app",StaticFiles(directory = FRONTEND_DIR, html=True), name="frontend")