from typing import Dict, Any, Optional

from postal.parser import parse_address

from .base import BaseAddressParser


class LibpostalParser(BaseAddressParser):
    """
    Default global parser using libpostal.
    Converts libpostal components into our internal schema.
    """

    def _components_to_iso_like(self, components) -> Dict[str, Any]:
        # components is a list of (value, label) tuples from libpostal
        result: Dict[str, Any] = {
            "country": "",
            "administrative_area": "",
            "locality": "",
            "postal_code": "",
            "thoroughfare": "",
            "premise": "",
            "raw_components": components,
        }

        for value, label in components:
            label = label.lower()

            if label == "country":
                result["country"] = value
            elif label in ("state", "province", "region"):
                result["administrative_area"] = value
            elif label in ("city", "town", "village", "suburb", "hamlet"):
                result["locality"] = value
            elif label == "postcode":
                result["postal_code"] = value
            elif label in ("road", "footway", "pedestrian", "path"):
                result["thoroughfare"] = value
            elif label in ("house_number", "house", "unit", "building"):
                result["premise"] = value

        return result

    def parse(self, raw_address: str, country_code: Optional[str] = None) -> Dict[str, Any]:
        components = parse_address(raw_address)
        iso_like = self._components_to_iso_like(components)

        # If caller knows the country_code, fill it when missing
        if country_code and not iso_like.get("country"):
            iso_like["country"] = country_code

        return iso_like