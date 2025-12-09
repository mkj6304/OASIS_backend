from dataclasses import dataclass
from typing import List

@dataclass
class DomainProfile:
    name: str
    description: str
    typical_attributes: List[str]
    required_fields: List[str]
    integration_keys: List[str]
    related_domains: List[str]
    research_applications: List[str]
