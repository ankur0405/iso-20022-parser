from abc import ABC, abstractmethod
from typing import Dict, Any, Optional


class BaseAddressParser(ABC):
    @abstractmethod
    def parse(self, raw_address: str, country_code: Optional[str] = None) -> Dict[str, Any]:
        """
        Return a normalized internal address dictionary, e.g.
        {
            "country": ...,
            "administrative_area": ...,
            "locality": ...,
            "postal_code": ...,
            "thoroughfare": ...,
            "premise": ...,
            ...
        }
        """
        ...