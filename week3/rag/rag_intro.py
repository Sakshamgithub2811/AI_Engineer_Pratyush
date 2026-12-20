import os

from pathlib import Path
from dotenv import load_dotenv, find_dotenv
from groq import Groq 
# ==============================================================================
# 1. Environment & API Client Setup
# ==============================================================================
load_dotenv(find_dotenv())
my_api_key = os.getenv("GROQ_API_KEY")

if not my_api_key:
    raise ValueError("API key kaha hai bhai")

client = Groq(api_key=my_api_key)
model = "openai/gpt-oss-120b"