import streamlit as st
import json
import os
from pathlib import Path

# --- BACKEND IMPORTS ---
try:
    from input_handler import AddressInputHandler
    from parsers import ParserRouter
    from parsers.llm_refiner import refine_address_with_gemini
    from iso20022 import to_iso20022_postaladdress24
    from iso20022_validator import ISO20022AddressValidator
except ImportError as e:
    st.error(f"❌ Critical Error: Could not import backend modules. Details: {e}")
    st.stop()

# --- 1. CONFIGURATION & SETUP ---
st.set_page_config(page_title="ISO 20022 Master Parser", layout="wide", page_icon="🌍")

BASE_DIR = Path(__file__).parent
CONFIG_DIR = BASE_DIR / "config"

@st.cache_resource
def load_backend_components():
    try:
        handler = AddressInputHandler()
        router = ParserRouter(config_path=CONFIG_DIR / "parser_config.yaml")
        validator = ISO20022AddressValidator(rules_path=CONFIG_DIR / "iso20022_rules.yaml")
        return handler, router, validator
    except Exception as e:
        return None, None, None

handler, router, validator = load_backend_components()

if not handler:
    st.error("Failed to initialize backend components. Check your 'config/' folder.")
    st.stop()

# --- 2. PIPELINE FUNCTION (FIXED) ---
def run_full_pipeline(input_payload, country_hint=None):
    """
    Robust pipeline with safety checks to prevent 'NoneType' errors.
    """
    try:
        # Step 1: Normalize
        normalized = handler.normalize(input_payload)
        if not normalized:
            return {"status": "error", "message": "Input normalization failed (empty result)."}
            
        raw_text = normalized.get("raw", "")
        final_hint = country_hint if country_hint else normalized.get("country_hint")

        # Step 2: Deterministic Parse
        internal_parse = router.parse(raw_text, country_code=final_hint)
        # SAFETY CHECK 1: If parser returns None, use empty dict
        if internal_parse is None:
            internal_parse = {}

        # Step 3: AI Refinement (Gemini)
        refined_data = None
        try:
            # Only run AI if we have an API key, otherwise skip to prevent errors
            if os.getenv("GOOGLE_API_KEY"):
                refined_data = refine_address_with_gemini(raw_text, internal_parse)
        except Exception as ai_error:
            print(f"⚠️ AI Refinement skipped due to error: {ai_error}")
            
        # SAFETY CHECK 2: If AI failed or returned None, fallback to deterministic parse
        if refined_data is None:
            refined_data = internal_parse

        # Step 4: Map to ISO 20022
        # refined_data is now guaranteed to be a dict (at worst, empty)
        iso_fields = to_iso20022_postaladdress24(refined_data)

        # Step 5: Validate
        validation_report = validator.validate(iso_fields, fallback_country=final_hint)

        return {
            "iso_fields": iso_fields,
            "validation": validation_report,
            "refined_intermediate": refined_data,
            "status": "success"
        }

    except Exception as e:
        # This catches unexpected crashes and shows them in the UI
        return {"status": "error", "message": f"Pipeline Crash: {str(e)}"}

# --- 3. UI LAYOUT ---

st.title("🌍 ISO 20022 Address Parser API")
st.markdown("### Powered by Hybrid AI (Regex + Libpostal + Gemini)")

if not os.getenv("GOOGLE_API_KEY"):
    st.warning("⚠️ `GOOGLE_API_KEY` not found. Running in **Deterministic Mode** (No AI refinement).")

tab1, tab2, tab3 = st.tabs(["📝 Unstructured Text", "🏗️ Legacy Fields", "🔧 Data Repair"])

payload = None
user_country_hint = None
ready_to_process = False

# --- TAB 1: UNSTRUCTURED TEXT ---
with tab1:
    st.markdown("**Paste a full address string.**")
    t1_input = st.text_area("Raw Address", height=100, placeholder="123 Main St, New York, NY 10001, USA")
    t1_hint = st.text_input("Country Hint (Optional)", placeholder="US")
    
    if st.button("Parse Address", key="btn_t1"):
        payload = t1_input
        user_country_hint = t1_hint
        ready_to_process = True

# --- TAB 2: LEGACY FIELDS ---
with tab2:
    st.markdown("**Map structured fields.**")
    col_a, col_b = st.columns(2)
    with col_a:
        l_addr1 = st.text_input("Address Line 1")
        l_city = st.text_input("City")
        l_state = st.text_input("State/Region")
    with col_b:
        l_addr2 = st.text_input("Address Line 2")
        l_zip = st.text_input("Postal Code")
        l_country = st.text_input("Country")

    if st.button("Parse Legacy Data", key="btn_t2"):
        payload = {
            "addr_line_1": l_addr1, "addr_line_2": l_addr2,
            "city": l_city, "state": l_state,
            "postal_code": l_zip, "country": l_country
        }
        user_country_hint = l_country
        ready_to_process = True

# --- TAB 3: DATA REPAIR ---
with tab3:
    st.markdown("**Paste mixed-up data.**")
    with st.form("repair_form"):
        c1, c2 = st.columns(2)
        j_1 = c1.text_input("Field A", placeholder="Unknown content")
        j_2 = c2.text_input("Field B", placeholder="Unknown content")
        j_3 = st.text_input("Field C", placeholder="Unknown content")
        
        if st.form_submit_button("Repair & Parse"):
            payload = {"field_a": j_1, "field_b": j_2, "field_c": j_3}
            ready_to_process = True

# --- 4. RESULTS DISPLAY ---
if ready_to_process and payload:
    st.divider()
    
    with st.spinner("Running Parser Pipeline..."):
        result = run_full_pipeline(payload, user_country_hint)

    if result["status"] == "error":
        st.error(f"❌ {result['message']}")
    else:
        iso = result["iso_fields"]
        val = result["validation"]
        
        if val["is_valid"]:
            st.success("✅ **ISO 20022 COMPLIANT**")
        else:
            st.error("❌ **VALIDATION FAILED**")

        col_res, col_val = st.columns([2, 1])

        with col_res:
            st.subheader("Mapped ISO 20022 Data")
            st.json(iso)
            with st.expander("Debug: Intermediate Data"):
                st.json(result["refined_intermediate"])

        with col_val:
            st.subheader("Validation Report")
            if val["missing_required"]:
                st.markdown("#### 🚨 Missing Fields")
                for field in val["missing_required"]:
                    st.write(f"- `{field}`")
            elif val["is_valid"]:
                st.markdown("No missing fields.")

            if val.get("length_violations"):
                st.markdown("#### 📏 Length Issues")
                for vio in val["length_violations"]:
                    st.write(f"- {vio}")
            
            st.info(f"Country: **{iso.get('Ctry', 'Unknown')}**")