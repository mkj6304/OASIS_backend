from typing import Dict, Any, List
from app.domain.base import BaseDomainAnalyzer
from app.models.domain_models import DomainProfile

class BiodiversityAnalyzer(BaseDomainAnalyzer):
    def get_domain_profile(self) -> DomainProfile:
        return DomainProfile(
            name="biodiversity",
            description="Species abundance and community structure",
            typical_attributes=[
                "species_richness", "shannon_diversity", "simpson_index",
                "evenness", "biomass", "abundance"
            ],
            required_fields=["site_id", "survey_date"],
            integration_keys=["site_id", "survey_id", "latitude", "longitude"],
            related_domains=["taxonomy", "oceanographic", "edna"],
            research_applications=[
                "Ecosystem health monitoring",
                "Conservation assessment",
                "Community structure analysis"
            ]
        )
    
    def generate_description(self, metadata: Dict[str, Any]) -> str:
        title = metadata.get("title", "Biodiversity dataset")
        return f"{title} provides biodiversity assessment data."
    
    def extract_attributes(self, metadata: Dict[str, Any]) -> List[str]:
        return self.profile.typical_attributes.copy()
    
    def assess_quality(self, metadata: Dict[str, Any]) -> str:
        return "Quality: GOOD"
