# main.py
import os
import uvicorn
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Union, Dict, Any, Optional

# Import your existing modules
from input_handler import AddressInputHandler
from parsers import ParserRouter
from parsers.llm_refiner import refine_address_with_gemini
from iso20022 import to_iso20022_postaladdress24
from iso20022_validator import ISO20022AddressValidator
from pathlib import Path

# --- Configuration ---
BASE_DIR = Path(__file__).parent
CONFIG_DIR = BASE_DIR / "config"

app = FastAPI(
    title="ISO 20022 Address Parser API",
    description="Converts global addresses into structured ISO 20022 format using Hybrid AI.",
    version="1.0.0"
)

# Initialize Components
try:
    handler = AddressInputHandler()
    router = ParserRouter(config_path=CONFIG_DIR / "parser_config.yaml")
    validator = ISO20022AddressValidator(rules_path=CONFIG_DIR / "iso20022_rules.yaml")
    print("✅ System components loaded successfully.")
except Exception as e:
    print(f"❌ Critical Error loading components: {e}")
    raise e

# --- Data Models (Pydantic) ---
class ParseRequest(BaseModel):
    # Accepts string OR dictionary (polymorphic input)
    address_input: Union[str, Dict[str, Any]]
    country_hint: Optional[str] = None

class ValidationReport(BaseModel):
    is_valid: bool
    missing_required: list
    length_violations: list

class ParseResponse(BaseModel):
    iso_fields: Dict[str, Any]
    validation: ValidationReport
    warnings: list

# --- Endpoints ---

@app.get("/")
def health_check():
    """Simple health check to ensure container is running."""
    return {"status": "active", "service": "ISO 20022 Parser"}

@app.post("/parse", response_model=ParseResponse)
def parse_address(request: ParseRequest):
    try:
        # 1. Normalize Input (The Funnel)
        normalized = handler.normalize(request.address_input)
        raw_text = normalized["raw"]
        
        # Prefer user hint, fallback to auto-detected hint, default to generic
        cc = request.country_hint or normalized["country_hint"]

        # 2. Deterministic Parse
        internal = router.parse(raw_text, country_code=cc)

        # 3. AI Refinement
        # (Pass raw_text + internal parse to Gemini)
        refined = refine_address_with_gemini(raw_text, internal)

        # 4. ISO Mapping
        iso = to_iso20022_postaladdress24(refined)

        # 5. Validation
        report = validator.validate(iso, fallback_country=cc)

        # 6. Construct Response
        return ParseResponse(
            iso_fields=iso,
            validation=ValidationReport(
                is_valid=report["is_valid"],
                missing_required=report["missing_required"],
                length_violations=report["length_violations"]
            ),
            warnings=refined.get("_integrity_warnings", [])
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    # Local dev run
    uvicorn.run(app, host="0.0.0.0", port=8000)