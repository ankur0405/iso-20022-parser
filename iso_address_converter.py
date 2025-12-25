# iso_address_converter.py

import os
import logging
import usaddress # Ensure this is installed: pip install usaddress
from pathlib import Path
from dotenv import load_dotenv

# Import your specific parsers
from parsers.llm_refiner import refine_address_with_gemini 
from parsers.us_parser import USAddressParser
from parsers.libpostal_parser import LibPostalParser
# We keep ParserRouter if you need it for other lookups, otherwise we use specific parsers below
from parsers import ParserRouter 

from iso20022 import to_iso20022_postaladdress24
from iso20022_validator import ISO20022AddressValidator
from input_handler import AddressInputHandler 

load_dotenv()
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

BASE_DIR = Path(__file__).parent

# Initialize Tools
# We instantiate specific parsers to use in our fallback logic
us_parser_tool = USAddressParser() 
libpostal_tool = LibPostalParser()
router = ParserRouter(config_path=BASE_DIR / "config" / "parser_config.yaml")
validator = ISO20022AddressValidator(rules_path=BASE_DIR / "config" / "iso20022_rules.yaml")
handler = AddressInputHandler()

def is_likely_us_address(text, country_hint=None):
    """
    Heuristic to check if we should apply the US-specific parser.
    """
    if country_hint == 'US' or country_hint == 'USA':
        return True
    
    text_upper = text.upper()
    if "USA" in text_upper or "UNITED STATES" in text_upper:
        return True
        
    # Simple check for US State codes at end of string
    us_states = [" NY ", " CA ", " TX ", " FL ", " IL ", " PA ", " OH ", " GA "]
    for state in us_states:
        if state in text_upper:
            return True
    return False

def smart_parse_address(raw_text, country_hint, use_gemini=True):
    """
    Implements the requested logic:
    1. If Gemini (and enabled) -> Use Gemini
    2. Else if US Address -> Use usaddress library
    3. Else -> Use Libpostal
    """
    
    # --- STRATEGY 1: GEMINI (AI) ---
    if use_gemini:
        logger.info("Strategy: Attempting Gemini AI...")
        try:
            # We pass an empty dict as 'internal' parsed data since Gemini is acting as the primary here
            refined = refine_address_with_gemini(raw_text, {})
            if refined:
                return refined
        except Exception as e:
            logger.warning(f"Gemini failed or timed out: {e}. Falling back...")

    # --- STRATEGY 2: US ADDRESS (Specialized) ---
    if is_likely_us_address(raw_text, country_hint):
        logger.info("Strategy: Detected US format. Using 'usaddress' library...")
        try:
            # Using the USAddressParser class from your parsers folder
            # If that file wraps the 'usaddress' library correctly
            result = us_parser_tool.parse(raw_text)
            if result:
                return result
        except Exception as e:
            logger.warning(f"US Parser failed: {e}. Falling back to global parser...")

    # --- STRATEGY 3: LIBPOSTAL (Global Fallback) ---
    logger.info("Strategy: Using Libpostal (Global Standard)...")
    try:
        # Use the LibPostal parser directly
        return libpostal_tool.parse(raw_text)
    except Exception as e:
        logger.error(f"Libpostal failed: {e}")
        return {"raw": raw_text} # Ultimate failure return

def run_test(input_data, description):
    print(f"\n--- SCENARIO: {description} ---")
    
    # 1. NORMALIZE
    normalized = handler.normalize(input_data)
    raw_text = normalized["raw"]
    country_hint = normalized["country_hint"]
    
    print(f"Generated Raw String: {raw_text}")

    # 2. SMART PARSE (The new logic)
    # Toggle use_gemini=True/False here to test different paths
    parsed_data = smart_parse_address(raw_text, country_hint, use_gemini=True)
    
    print(f"Parsed Data: {parsed_data}")

    # 3. ISO MAP
    iso = to_iso20022_postaladdress24(parsed_data)
    
    # 4. VALIDATE
    report = validator.validate(iso, fallback_country=country_hint)
    
    print(f"Final Output: {iso}")
    if not report['is_valid']:
        print("Status: ❌ Invalid", report['missing_required'])
    else:
        print("Status: ✅ Valid")

test_cases = [
    # Complex/Messy -> Good for Gemini
    ("The white house near the mcdonalds in Austin TX", "US"),
    # Standard US -> Good for usaddress
    ("123 Main St, New York, NY 10001", "US"),
    # International -> Good for Libpostal
    ("Unit 4, 12-14 O'Connell Street, Sydney NSW 2000, Australia", "AU"),
]

if __name__ == "__main__":
    for addr, cc in test_cases:
        run_test(addr, f"Testing {cc}")