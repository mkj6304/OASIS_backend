from typing import Dict, Any
from app.models.schemas import DatasetAnalysis
from app.domain import get_analyzer
from app.utils.validators import validate_metadata
from app.utils.parsers import parse_spatial_coverage, parse_temporal_coverage

class MetadataAnalyzerService:
    @staticmethod
    async def analyze(metadata: Dict[str, Any]) -> DatasetAnalysis:
        # Validate
        is_valid, errors = validate_metadata(metadata)
        if not is_valid:
            raise ValueError(f"Invalid metadata: {', '.join(errors)}")
        
        # Get domain analyzer
        domain = metadata.get("domain")
        analyzer = get_analyzer(domain)
        
        # Extract info
        dataset_id = metadata.get("dataset_id", "unknown")
        title = metadata.get("title", "Untitled Dataset")
        
        # Generate analysis
        description = analyzer.generate_description(metadata)
        attributes = analyzer.extract_attributes(metadata)
        quality = analyzer.assess_quality(metadata)
        
        # Relationships
        relationships = {}
        for related_domain in analyzer.profile.related_domains:
            relationships[related_domain] = [
                f"Can be linked via {', '.join(analyzer.profile.integration_keys[:3])}"
            ]
        
        # Integration potential
        integration = f"Integrates with {', '.join(analyzer.profile.related_domains)} "
        integration += f"using keys: {', '.join(analyzer.profile.integration_keys)}"
        
        # Processing status
        processing = metadata.get("processing_stages", [])
        if processing:
            latest = processing[-1]
            proc_status = f"{latest.get('stage')}: {latest.get('status')}"
        else:
            proc_status = "unknown"
        
        # Recommendations
        recommendations = []
        if not title or title == "":
            recommendations.append("Add descriptive title")
        
        spatial = metadata.get("spatial_coverage", {})
        if not spatial.get("lat_min"):
            recommendations.append("Add spatial coverage")
        
        if not recommendations:
            recommendations.append("Metadata is well-structured")
        
        return DatasetAnalysis(
            dataset_id=dataset_id,
            domain=domain,
            title=title,
            description=description,
            key_attributes=attributes,
            cross_domain_relationships=relationships,
            research_applications=analyzer.profile.research_applications,
            integration_potential=integration,
            data_quality_summary=quality,
            recommendations=recommendations,
            spatial_extent=parse_spatial_coverage(metadata),
            temporal_extent=parse_temporal_coverage(metadata),
            processing_status=proc_status
        )
