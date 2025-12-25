# parsers/llm_refiner.py

import os
import json
import logging
import google.generativeai as genai

# Setup Logger
logger = logging.getLogger(__name__)

# --- 1. CONFIGURE API KEY ---
api_key = os.getenv("GOOGLE_API_KEY")

if not api_key:
    logger.warning("GOOGLE_API_KEY not found in environment variables. Gemini calls will fail.")
else:
    genai.configure(api_key=api_key)

def refine_address_with_gemini(address_string, previous_parsed_result=None):
    """
    Parses an address string into strict ISO 20022 format using Google Gemini.
    
    Args:
        address_string (str): The raw address text.
        previous_parsed_result (dict): Optional data from previous parsers (unused but kept for signature compatibility).
        
    Returns:
        dict: The structured address data.
    """
    
    # Check if API key is configured
    if not api_key:
        logger.error("Attempted to call Gemini without an API key.")
        return None

    # Use a fast, cost-effective model (Flash is ideal for high-volume tasks)
    model = genai.GenerativeModel('gemini-1.5-flash')

    # --- 2. COMPREHENSIVE ISO 20022 PROMPT ---
    prompt = f"""
    You are an expert in ISO 20022 address standards.
    Task: Parse the following unstructured address into a structured JSON object.

    Input Address: "{address_string}"

    **Strict Parsing Rules:**
    1. **Allowed Fields:** Map ONLY to these ISO 20022 PostalAddress fields:
       - `StrtNm` (Street Name) -> e.g., "South Church Street", "Main St"
       - `BldgNb` (Building Number) -> e.g., "D-412", "15"
       - `BldgNm` (Building Name) -> e.g., "Ugland House", "River View Apts"
       - `PstBx` (Post Box) -> e.g., "PO Box 309"
       - `Flr` (Floor) -> e.g., "2nd Floor"
       - `Room` (Room/Suite) -> e.g., "Suite 500"
       - `Dept` (Department) -> e.g., "Human Resources"
       - `TwnNm` (Town/City) -> e.g., "George Town", "New York"
       - `CtrySubDvsn` (State/Province/Region) -> e.g., "Grand Cayman", "NY", "Bavaria"
       - `PstCd` (Post Code) -> e.g., "KY1-1104", "10001"
       - `Ctry` (Country Code) -> 2-letter ISO 3166 code only (e.g., "KY", "US", "DE")

    2. **Handling Ambiguity:**
       - If a specific field is not found, omit it from the JSON. Do not send null or empty strings.
       - If you cannot determine the Country Code (Ctry), try to infer it from the city/state.

    3. **Output Format:**
       - Return ONLY valid JSON.
       - Do not include markdown formatting (like ```json).
       - Do not include explanations.

    **Example Output:**
    {{
      "BldgNb": "123",
      "StrtNm": "Main St",
      "TwnNm": "New York",
      "CtrySubDvsn": "NY",
      "Ctry": "US"
    }}
    """

    try:
        # --- 3. CALL THE API ---
        response = model.generate_content(prompt)
        
        # --- 4. CLEAN AND PARSE RESPONSE ---
        cleaned_text = response.text.strip()
        
        # Remove markdown code blocks if the model adds them
        if cleaned_text.startswith("```"):
            cleaned_text = cleaned_text.replace("```json", "").replace("```", "")
        
        parsed_json = json.loads(cleaned_text)
        return parsed_json

    except Exception as e:
        logger.error(f"Gemini parsing error: {e}")
        return None