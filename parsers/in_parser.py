# parsers/in_parser.py

from typing import Dict, Any, Optional
import re

from .base import BaseAddressParser
from .libpostal_parser import LibpostalParser


class IndiaAddressParser(BaseAddressParser):
    def __init__(self) -> None:
        self._libpostal = LibpostalParser()

    def parse(self, raw_address: str, country_code: Optional[str] = None) -> Dict[str, Any]:
        """
        Parse an Indian address using libpostal, then apply simple
        rule-based logic to derive sub-locality and clean city name.
        """
        internal = self._libpostal.parse(raw_address, "IN")

        locality = (internal.get("locality") or "").strip()
        state = (internal.get("administrative_area") or "").strip()
        postal_code = internal.get("postal_code") or ""

        # Derive sub-locality from raw string
        sub_locality = self._derive_sub_locality_from_raw(
            raw_address,
            city_hint=locality,
            postal_code=postal_code,
        )
        if sub_locality:
            internal["sub_locality"] = sub_locality

        # Clean city name, being careful not to lose it when state is present
        if locality:
            internal["locality"] = self._clean_city_name(locality, state)

        return internal

    # -------------------------------------------------------------- #
    # Helpers
    # -------------------------------------------------------------- #

    def _derive_sub_locality_from_raw(
        self,
        raw: str,
        city_hint: str,
        postal_code: str,
    ) -> str:

        if not raw or not city_hint:
            return ""

        raw_norm = raw.lower()
        city_norm = city_hint.lower()

        # Remove trailing ", India"
        raw_norm = re.sub(r",\s*india\b", "", raw_norm)

        parts = [p.strip() for p in raw_norm.split(",") if p.strip()]
        if len(parts) < 3:
            return ""

        # Find city-containing part
        city_index = None
        for i, part in enumerate(parts):
            if city_norm in part:
                city_index = i
                break

        if city_index is None or city_index == 0:
            return ""

        # Sub-locality is the previous part
        sub = parts[city_index - 1].strip()

        # Basic sanity checks
        if not sub or sub == parts[0]:
            return ""

        # Capitalize nicely
        return " ".join(w.capitalize() for w in sub.split())

    def _clean_city_name(self, locality: str, state: str) -> str:
        """
        Clean up the 'locality' field to derive the city name.

        Handles cases like:
          - "Shivaji Nagar, Pune"        -> "Pune"
          - "Pune MH" / "Pune, MH"       -> "Pune" (state separated)
          - "Shivaji Nagar, Pune MH"     -> "Pune" (not "MH" or "Nagar")
        """
        loc = locality.strip()
        if not loc:
            return loc

        state_low = (state or "").strip().lower()

        # 1) If locality contains commas, assume last meaningful part is city
        parts = [p.strip() for p in loc.split(",") if p.strip()]
        if parts:
            # Example: "Shivaji Nagar, Pune MH"
            last = parts[-1]

            # If the last part ends in the state token, strip it from there
            if state_low and last.lower().endswith(" " + state_low):
                # "Pune MH" -> "Pune"
                last = last[: -len(state_low) - 1].strip()

            # If that last part is now empty, fall back to previous part
            if not last and len(parts) > 1:
                last = parts[-2]

            if last:
                return " ".join(last.split())

        # 2) No commas, but locality might be like "Pune MH"
        if state_low:
            low = loc.lower()
            if low.endswith(" " + state_low):
                loc = loc[: -len(state_low) - 1].strip()
                return " ".join(loc.split())

        # 3) Fallback: return as-is, but normalized
        return " ".join(loc.split())