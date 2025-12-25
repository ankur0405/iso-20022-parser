# iso20022.py
from typing import Dict, Any, Optional

# Standard ISO Country Code Map (Partial)
COUNTRY_MAP = {
    "INDIA": "IN", "UNITED STATES": "US", "USA": "US",
    "UNITED KINGDOM": "GB", "UK": "GB", "SINGAPORE": "SG",
    "AUSTRALIA": "AU", "CANADA": "CA", "GERMANY": "DE",
    "FRANCE": "FR", "JAPAN": "JP"
}

def _normalize_country_code(val: str) -> str:
    """Ensure country is 2-char code."""
    if not val: return ""
    v = str(val).strip().upper()
    if len(v) == 2: return v
    return COUNTRY_MAP.get(v, v[:2])

def _norm(s: Optional[str]) -> str:
    if not s: return ""
    return " ".join(str(s).split()).strip()

def _add(d: Dict[str, Any], key: str, value: Optional[str]) -> None:
    if value: d[key] = value

def internal_to_iso_struct(internal: Dict[str, Any]) -> Dict[str, Any]:
    """
    Maps internal parser keys to strict ISO 20022 <PstlAdr> fields.
    """
    iso: Dict[str, Any] = {}

    # 1. Identity / Organization / Care Of -> Maps to Dept/SubDept
    # We combine 'department' and 'care_of' to ensure no data loss at the top
    dept_parts = []
    if internal.get("department"): dept_parts.append(internal["department"])
    if internal.get("care_of"): dept_parts.append(f"C/O {internal['care_of']}")
    
    _add(iso, "Dept", " - ".join(dept_parts))
    _add(iso, "SubDept", _norm(internal.get("sub_department")))

    # 2. Postal Details
    _add(iso, "PstBx", _norm(internal.get("po_box")))
    _add(iso, "StrtNm", _norm(internal.get("thoroughfare")))
    _add(iso, "BldgNm", _norm(internal.get("building_name")))
    _add(iso, "BldgNb", _norm(internal.get("premise")))
    _add(iso, "Flr", _norm(internal.get("floor")))
    _add(iso, "Room", _norm(internal.get("room")))

    # 3. Location Details
    _add(iso, "TwnLctnNm", _norm(internal.get("sub_locality"))) # Neighbourhood -> TownLocation
    _add(iso, "DstrctNm", _norm(internal.get("city_district"))) # District
    _add(iso, "TwnNm", _norm(internal.get("locality")))         # City/Town
    _add(iso, "CtrySubDvsn", _norm(internal.get("administrative_area"))) # State
    _add(iso, "PstCd", _norm(internal.get("postal_code")))
    
    # 4. Country Standardization
    ctry_raw = _norm(internal.get("country"))
    _add(iso, "Ctry", _normalize_country_code(ctry_raw))

    # 5. Hybrid Fallback (Address Line)
    # If we have unstructured parts that don't fit above, or for hybrid compliance:
    adr_lines = []
    # Example: If street is missing but we have a raw string, put it here?
    # For now, we leave AdrLine empty unless you specifically want a Hybrid copy.
    
    if adr_lines:
        iso["AdrLine"] = adr_lines

    return iso

# Legacy wrapper
def to_iso20022_postaladdress24(internal: Dict[str, Any], mode: str = "struct") -> Dict[str, Any]:
    return internal_to_iso_struct(internal)