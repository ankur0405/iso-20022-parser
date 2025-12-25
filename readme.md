# 🌍 ISO 20022 Address Parser & Validator

**A hybrid AI engine that converts unstructured global addresses into strict ISO 20022 `PostalAddress` format.**

![Python](https://img.shields.io/badge/Python-3.9%2B-blue)
![FastAPI](https://img.shields.io/badge/FastAPI-Backend-green)
![Streamlit](https://img.shields.io/badge/Streamlit-Frontend-red)
![ISO 20022](https://img.shields.io/badge/Standard-ISO%2020022-orange)

## 📖 Overview

This project solves the complex problem of mapping messy, inconsistent address data (from emails, legacy SQL databases, or raw text) into the structured **ISO 20022** banking standard.

It uses a **Hybrid Pipeline**:
1.  **Deterministic Parsing:** Fast regex and rule-based parsing (Libpostal/USAddress) for standard formats.
2.  **Generative AI Refinement:** Uses Google Gemini (LLM) to "reason" through complex, jumbled, or non-Latin addresses.
3.  **Strict Validation:** Ensures output meets country-specific ISO length and presence rules.

---

## 🚀 Features

* **Dual Interface:** * **Web UI (`app.py`):** Interactive testing, legacy field mapping, and "repair" mode.
    * **REST API (`main.py`):** Production-ready FastAPI endpoint for integration.
* **ISO 20022 Mapping:** Automatically separates data into `StrtNm`, `BldgNb`, `PstBx`, `TwnNm`, `CtrySubDvsn`, etc.
* **Validation Engine:** Checks for missing fields (e.g., Postcode required in US/UK) and field length limits (e.g., `TwnNm` max 35 chars).
* **Data Repair:** Can take inputs where City/Street are swapped and intelligently reassign them.

---

## 📂 Project Structure

```text
.
├── app.py                 # Streamlit Web Interface (Frontend)
├── main.py                # FastAPI Backend (REST API)
├── input_handler.py       # Normalizes input (dict/string) into standard format
├── iso20022.py            # Maps parsed data to ISO 20022 keys
├── iso20022_validator.py  # Validation logic (ValidationReport)
├── parsers/               # Parsing Logic
│   ├── __init__.py        # Router logic
│   └── llm_refiner.py     # Google Gemini integration
└── config/                # Configuration Files
    ├── iso20022_rules.yaml
    └── parser_config.yaml