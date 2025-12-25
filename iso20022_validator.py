# iso20022_validator.py

from pathlib import Path
from typing import Dict, Any, List, Optional
import yaml

# ISO 20022 Field Limits (PostalAddress24)
ISO_MAX_LENGTHS = {
    "StrtNm": 70, "BldgNb": 16, "PstCd": 16, "TwnNm": 35, "CtrySubDvsn": 35, "Ctry": 2,
    "Dept": 70, "SubDept": 70, "BldgNm": 35, "Flr": 70, "Rm": 70, "PstBx": 16,
    "TwnLctnNm": 35, "DstrctNm": 35, "AdrLine": 70
}

class ISO20022AddressValidator:
    def __init__(self, rules_path: Path):
        with open(rules_path, "r", encoding="utf-8") as f:
            self.cfg = yaml.safe_load(f) or {}

        self.global_rules = self.cfg.get("default", {}) or {}
        self.groups = self.cfg.get("groups", {}) or {}
        self.country_map = self.cfg.get("countries", {}) or {}

    def _get_country_code(self, iso_addr: Dict[str, Any], fallback: Optional[str]) -> Optional[str]:
        return (iso_addr.get("Ctry") or fallback or "").upper() or None

    def _merge_lists(self, *lists) -> List[str]:
        """Merges multiple lists, removing duplicates, preserving order."""
        result = []
        for lst in lists:
            if not lst: continue
            for item in lst:
                if item not in result:
                    result.append(item)
        return result

    def _resolve_rules(self, country_code: Optional[str]) -> Dict[str, List[str]]:
        """
        Resolves the final rule set by merging:
        Default -> Group (if any) -> Specific (if any)
        """
        # 1. Start with Global Defaults
        final_req = list(self.global_rules.get("required", []))
        final_rec = list(self.global_rules.get("recommended", []))

        # If no country known, return just defaults
        if not country_code or country_code not in self.country_map:
            return {"required": final_req, "recommended": final_rec}

        # 2. Get Country Configuration
        c_config = self.country_map[country_code]
        
        # 3. Apply Group Rules (if 'use_group' is present)
        group_name = c_config.get("use_group")
        if group_name and group_name in self.groups:
            g_rules = self.groups[group_name]
            final_req = self._merge_lists(final_req, g_rules.get("required", []))
            final_rec = self._merge_lists(final_rec, g_rules.get("recommended", []))

        # 4. Apply Country Specific Rules (if 'required' list is present)
        if "required" in c_config:
            final_req = self._merge_lists(final_req, c_config["required"])
        if "recommended" in c_config:
            final_rec = self._merge_lists(final_rec, c_config["recommended"])

        return {"required": final_req, "recommended": final_rec}

    def validate(self, iso_addr: Dict[str, Any], *, fallback_country: Optional[str] = None) -> Dict[str, Any]:
        country_code = self._get_country_code(iso_addr, fallback_country)
        rules = self._resolve_rules(country_code)
        
        required_fields = rules["required"]
        missing_required = []
        length_violations = []

        # 1. Check Required Fields
        for field in required_fields:
            if field == "StrtNm_or_PstBx":
                if not iso_addr.get("StrtNm") and not iso_addr.get("PstBx"):
                    missing_required.append("StrtNm OR PstBx")
            elif not iso_addr.get(field):
                missing_required.append(field)

        # 2. Check Field Lengths
        for key, value in iso_addr.items():
            if key == "AdrLine":
                for i, line in enumerate(value):
                    if len(str(line)) > ISO_MAX_LENGTHS["AdrLine"]:
                        length_violations.append(f"AdrLine[{i}] > 70 chars")
            elif key in ISO_MAX_LENGTHS:
                limit = ISO_MAX_LENGTHS[key]
                if len(str(value)) > limit:
                    length_violations.append(f"{key} ({len(value)}) > {limit} chars")

        is_valid = (len(missing_required) == 0) and (len(length_violations) == 0)

        return {
            "is_valid": is_valid,
            "country_code": country_code,
            "missing_required": missing_required,
            "length_violations": length_violations,
            "iso_fields": iso_addr
        }