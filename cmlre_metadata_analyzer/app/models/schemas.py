from pydantic import BaseModel, Field
from typing import Dict, Any, List, Optional
from datetime import datetime

class MetadataInput(BaseModel):
    metadata: Dict[str, Any]

class DatasetAnalysis(BaseModel):
    dataset_id: str
    domain: str
    title: str
    description: str
    key_attributes: List[str]
    cross_domain_relationships: Dict[str, List[str]]
    research_applications: List[str]
    integration_potential: str
    data_quality_summary: str
    recommendations: List[str]
    spatial_extent: Optional[Dict] = None
    temporal_extent: Optional[Dict] = None
    processing_status: str
    generated_at: str = Field(default_factory=lambda: datetime.utcnow().isoformat())
