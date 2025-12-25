# input_handler.py
from typing import Dict, Any, Union, Optional

class AddressInputHandler:
    """
    Normalizes different address input formats into a standard 
    'raw_address' string and 'country_code' hint for the pipeline.
    """

    def normalize(self, data: Union[str, Dict[str, Any]]) -> Dict[str, str]:
        if isinstance(data, str):
            return self._handle_string(data)
        elif isinstance(data, dict):
            # Check if it looks like Legacy UI (has specific keys)
            if "care_of_1" in data or "street" in data:
                return self._handle_legacy_ui(data)
            # Otherwise treat as Generic/ISO Dict
            else:
                return self._handle_dict(data)
        else:
            raise ValueError("Unsupported input format")

    def _handle_string(self, text: str) -> Dict[str, str]:
        # Try to guess country code if it's at the end, else None
        # (The main pipeline will handle extraction, this is just a pass-through)
        return {"raw": text, "country_hint": None}

    def _handle_legacy_ui(self, d: Dict[str, str]) -> Dict[str, str]:
        """
        Legacy: 2 lines care_of, 1 street, 1 apt, 1 city, 1 state, 1 zip, 1 ctry
        """
        parts = []
        
        # 1. Identity / Dept (We prioritize these at the start)
        co1 = d.get("care_of_1", "").strip()
        co2 = d.get("care_of_2", "").strip()
        if co1: parts.append(co1)
        if co2: parts.append(co2)
        
        # 2. Address Lines
        st = d.get("street", "").strip()
        apt = d.get("apt", "").strip() # Suite/Apt
        if st: parts.append(st)
        if apt: parts.append(apt)
        
        # 3. Location
        city = d.get("city", "").strip()
        state = d.get("state", "").strip()
        zip_code = d.get("zip", "").strip()
        country = d.get("ctry", "").strip()
        
        if city: parts.append(city)
        if state: parts.append(state)
        if zip_code: parts.append(zip_code)
        if country: parts.append(country)
        
        # Join with commas for the parser
        raw_str = ", ".join(parts)
        return {"raw": raw_str, "country_hint": country if len(country)==2 else None}

    def _handle_dict(self, d: Dict[str, str]) -> Dict[str, str]:
        """
        Jumbled ISO or Dictionary: Just concatenate all values.
        The LLM is smart enough to re-sort them.
        """
        # Filter out empty values and join
        valid_parts = [str(v).strip() for v in d.values() if v and str(v).strip()]
        raw_str = ", ".join(valid_parts)
        
        # Try to find a country hint in common keys
        hint = d.get("Ctry") or d.get("country") or d.get("Country")
        return {"raw": raw_str, "country_hint": hint if hint and len(hint)==2 else None}