import os
import google.generativeai as genai
from dotenv import load_dotenv

# Load env to get your GEMINI_API_KEY
load_dotenv()
genai.configure(api_key=os.getenv("GEMINI_API_KEY"))

print("Searching for available models...")
try:
    for m in genai.list_models():
        if 'generateContent' in m.supported_generation_methods:
            print(f"- {m.name}")
except Exception as e:
    print(f"Error connecting: {e}")