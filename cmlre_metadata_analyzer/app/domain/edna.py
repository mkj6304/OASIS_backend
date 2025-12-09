from typing import Dict, Any, List
from app.domain.base import BaseDomainAnalyzer
from app.models.domain_models import DomainProfile

class EdnaAnalyzer(BaseDomainAnalyzer):
    def get_domain_profile(self) -> DomainProfile:
        return DomainProfile(
            name="edna",
            description="Environmental DNA sequences",
            typical_attributes=[
                "sequence_id", "sequence_length", "quality_score",
                "gc_content", "taxonomic_assignment", "sample_id"
            ],
            required_fields=["sequence_id", "sequence"],
            integration_keys=["sample_id", "sequence_id", "taxonomic_id"],
            related_domains=["taxonomy", "oceanographic", "biodiversity"],
            research_applications=[
                "Non-invasive biodiversity monitoring",
                "Rare species detection",
                "Ecosystem health assessment"
            ]
        )
    
    def generate_description(self, metadata: Dict[str, Any]) -> str:
        title = metadata.get("title", "eDNA dataset")
        return f"{title} contains environmental DNA sequences for biodiversity assessment."
    
    def extract_attributes(self, metadata: Dict[str, Any]) -> List[str]:
        return self.profile.typical_attributes.copy()
    
    def assess_quality(self, metadata: Dict[str, Any]) -> str:
        processing = metadata.get("processing_stages", [])
        completed = sum(1 for s in processing if s.get("status") == "completed")
        total = len(processing) if processing else 1
        
        return f"Quality: {(completed/total)*100:.0f}%. {completed}/{total} stages completed"
