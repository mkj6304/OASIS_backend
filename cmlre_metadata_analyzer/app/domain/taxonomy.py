from typing import Dict, Any, List
from app.domain.base import BaseDomainAnalyzer
from app.models.domain_models import DomainProfile

class TaxonomyAnalyzer(BaseDomainAnalyzer):
    def get_domain_profile(self) -> DomainProfile:
        return DomainProfile(
            name="taxonomy",
            description="Species classification and taxonomic information",
            typical_attributes=[
                "scientific_name", "common_name", "family", "genus",
                "species", "taxonomic_rank", "conservation_status"
            ],
            required_fields=["scientific_name"],
            integration_keys=["scientific_name", "species_code", "taxonomic_id"],
            related_domains=["oceanographic", "edna", "biodiversity"],
            research_applications=[
                "Species inventory",
                "Biodiversity assessment",
                "Conservation planning",
                "Fisheries management"
            ]
        )
    
    def generate_description(self, metadata: Dict[str, Any]) -> str:
        title = metadata.get("title", "Taxonomy dataset")
        return f"{title} contains taxonomic classification and species information."
    
    def extract_attributes(self, metadata: Dict[str, Any]) -> List[str]:
        return self.profile.typical_attributes.copy()
    
    def assess_quality(self, metadata: Dict[str, Any]) -> str:
        processing = metadata.get("processing_stages", [])
        failed = [s for s in processing if s.get("status") == "failed"]
        
        if failed:
            return f"Quality: NEEDS ATTENTION. {len(failed)} stages failed"
        
        return "Quality: GOOD"
