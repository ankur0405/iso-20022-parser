from typing import Dict, Any, Optional

import usaddress

from .base import BaseAddressParser


class USAddressParser(BaseAddressParser):
    """
    US-specific parser using the usaddress library.
    """

    def parse(self, raw_address: str, country_code: Optional[str] = None) -> Dict[str, Any]:
        tagged, _ = usaddress.tag(raw_address)

        result: Dict[str, Any] = {
            "country": "US",
            "administrative_area": "",
            "locality": "",
            "postal_code": "",
            "thoroughfare": "",
            "premise": "",
            "raw_components": tagged,
        }

        # Admin area (state)
        if "StateName" in tagged:
            result["administrative_area"] = tagged["StateName"]

        # Locality (city)
        if "PlaceName" in tagged:
            result["locality"] = tagged["PlaceName"]

        # Postal code
        if "ZipCode" in tagged:
            result["postal_code"] = tagged["ZipCode"]

        # Street / thoroughfare
        street_parts = []
        for key in ("AddressNumber", "StreetNamePreDirectional", "StreetName", "StreetNamePostType"):
            if key in tagged:
                street_parts.append(tagged[key])

        if street_parts:
            result["thoroughfare"] = " ".join(street_parts)

        # Premise can be address number, unit, etc.
        if "AddressNumber" in tagged:
            result["premise"] = tagged["AddressNumber"]

        return result