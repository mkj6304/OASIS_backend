from typing import Dict, Any, List
from app.domain.base import BaseDomainAnalyzer
from app.models.domain_models import DomainProfile

class OceanographicAnalyzer(BaseDomainAnalyzer):
    def get_domain_profile(self) -> DomainProfile:
        return DomainProfile(
            name="oceanographic",
            description="Physical and chemical oceanographic measurements",
            typical_attributes=[
                "latitude", "longitude", "depth", "temperature", "salinity",
                "dissolved_oxygen", "pH", "turbidity", "chlorophyll_a"
            ],
            required_fields=["latitude", "longitude"],
            integration_keys=["latitude", "longitude", "depth", "datetime", "station_id"],
            related_domains=["taxonomy", "edna", "biodiversity"],
            research_applications=[
                "Climate change monitoring",
                "Marine ecosystem health assessment",
                "Species habitat modeling",
                "Water quality monitoring"
            ]
        )
    
    def generate_description(self, metadata: Dict[str, Any]) -> str:
        title = metadata.get("title", "Oceanographic dataset")
        spatial = metadata.get("spatial_coverage", {})
        temporal = metadata.get("temporal_coverage", {})
        
        desc = f"{title} contains oceanographic measurements "
        
        if spatial.get("marine_zone"):
            desc += f"from the {spatial['marine_zone']} "
        
        if spatial.get("lat_min") is not None:
            desc += f"covering {spatial['lat_min']} to {spatial['lat_max']} degrees latitude "
        
        if temporal.get("start_time"):
            desc += f"collected from {temporal['start_time']} to {temporal['end_time']}."
        
        return desc
    
    def extract_attributes(self, metadata: Dict[str, Any]) -> List[str]:
        attrs = self.profile.typical_attributes.copy()
        
        spatial = metadata.get("spatial_coverage", {})
        if spatial.get("depth_min") is not None:
            attrs.append("depth_profile")
        
        return list(set(attrs))
    
    def assess_quality(self, metadata: Dict[str, Any]) -> str:
        quality_info = metadata.get("quality_indicators", {})
        
        if quality_info:
            status = quality_info.get("overall_status", "UNKNOWN")
            return f"Quality: {status}"
        
        processing = metadata.get("processing_stages", [])
        completed = sum(1 for s in processing if s.get("status") == "completed")
        return f"Processing: {completed}/{len(processing)} stages completed"
