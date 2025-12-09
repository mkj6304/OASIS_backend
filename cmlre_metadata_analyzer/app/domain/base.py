from abc import ABC, abstractmethod
from typing import Dict, Any, List
from app.models.domain_models import DomainProfile

class BaseDomainAnalyzer(ABC):
    def __init__(self):
        self.profile = self.get_domain_profile()
    
    @abstractmethod
    def get_domain_profile(self) -> DomainProfile:
        pass
    
    @abstractmethod
    def generate_description(self, metadata: Dict[str, Any]) -> str:
        pass
    
    @abstractmethod
    def extract_attributes(self, metadata: Dict[str, Any]) -> List[str]:
        pass
    
    @abstractmethod
    def assess_quality(self, metadata: Dict[str, Any]) -> str:
        pass
