from pathlib import Path
from typing import Dict, Optional

import yaml

from .base import BaseAddressParser
from .libpostal_parser import LibpostalParser
from .us_parser import USAddressParser
from .in_parser import IndiaAddressParser


PARSER_REGISTRY: Dict[str, type[BaseAddressParser]] = {
    "libpostal": LibpostalParser,
    "us": USAddressParser,
    "in": IndiaAddressParser,
}


def load_config(path: Path) -> dict:
    with open(path, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f)
        return data or {}


class ParserRouter:
    """
    Routes parsing requests to the appropriate parser based on country code,
    using the YAML config file.
    """

    def __init__(self, config_path: Path):
        cfg = load_config(config_path)

        # Default parser name
        self.default_parser: str = cfg.get("default", "libpostal")

        # Build country -> parser map safely (ignore weird keys/values)
        self.country_map: Dict[str, str] = {}
        countries_cfg = cfg.get("countries") or {}

        if isinstance(countries_cfg, dict):
            for cc, v in countries_cfg.items():
                # keys must be strings like "US", "IN", etc.
                if not isinstance(cc, str):
                    continue
                if not isinstance(v, dict):
                    continue
                parser_name = v.get("parser")
                if not isinstance(parser_name, str):
                    continue
                self.country_map[cc.upper()] = parser_name

        self._instances: Dict[str, BaseAddressParser] = {}

    def _get_parser(self, name: str) -> BaseAddressParser:
        if name not in self._instances:
            cls = PARSER_REGISTRY.get(name)
            if cls is None:
                raise ValueError(f"Unknown parser: {name}")
            self._instances[name] = cls()
        return self._instances[name]

    def parse(self, address: str, country_code: Optional[str] = None):
        parser_name = self.default_parser
        if country_code:
            parser_name = self.country_map.get(country_code.upper(), self.default_parser)
        parser = self._get_parser(parser_name)
        return parser.parse(address, country_code=country_code)