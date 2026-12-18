# app/schemas/crossdomain_schema.py
"""
Cross-Domain Integration Schemas
Pydantic models for request/response validation
"""

from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional, Union
from enum import Enum
from datetime import datetime

class DataDomainEnum(str, Enum):
    OCEANOGRAPHIC = "oceanographic"
    TAXONOMY = "taxonomy"
    EDNA = "edna"
    BIODIVERSITY = "biodiversity"
    OTOLITH = "otolith"

class SpatialCoverageSchema(BaseModel):
    lat_min: float = Field(..., description="Minimum latitude")
    lat_max: float = Field(..., description="Maximum latitude")
    lon_min: float = Field(..., description="Minimum longitude")
    lon_max: float = Field(..., description="Maximum longitude")
    depth_min: Optional[float] = Field(None, description="Minimum depth in meters")
    depth_max: Optional[float] = Field(None, description="Maximum depth in meters")
    marine_zone: Optional[str] = Field(None, description="Marine zone identifier")

class TemporalCoverageSchema(BaseModel):
    start_time: str = Field(..., description="Start time in ISO format")
    end_time: Optional[str] = Field(None, description="End time in ISO format")
    duration_days: Optional[float] = Field(None, description="Duration in days")

class DatasetSchema(BaseModel):
    dataset_id: str = Field(..., description="Unique dataset identifier")
    title: str = Field(..., description="Dataset title")
    domain: DataDomainEnum = Field(..., description="Data domain")
    source: str = Field(..., description="Data source (oasis or crossdomain)")
    processing_status: Optional[str] = Field(None, description="Processing status")
    spatial_coverage: Optional[SpatialCoverageSchema] = None
    temporal_coverage: Optional[TemporalCoverageSchema] = None
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Additional metadata")

class OtolithRecordSchema(BaseModel):
    otolith_id: str = Field(..., description="Unique otolith identifier")
    scientific_name: str = Field(..., description="Scientific species name")
    family: str = Field(..., description="Taxonomic family")
    image_url: str = Field(..., description="URL to otolith image")
    detail_url: str = Field(..., description="URL to detailed information")
    latitude: float = Field(..., description="Collection latitude")
    longitude: float = Field(..., description="Collection longitude")
    collection_date: str = Field(..., description="Collection date")
    locality: str = Field(..., description="Collection locality")
    source: str = Field(..., description="Data source")

class SummaryDataSchema(BaseModel):
    total_datasets: int = Field(..., description="Total number of datasets")
    otolith_records: int = Field(..., description="Total otolith records")
    spatial_coverage_available: int = Field(..., description="Datasets with spatial coverage")
    temporal_coverage_available: int = Field(..., description="Datasets with temporal coverage")
    by_domain: Dict[str, int] = Field(..., description="Dataset count by domain")
    integration_keys: List[str] = Field(default_factory=list, description="Available integration keys")

class SpeciesSearchResultsSchema(BaseModel):
    taxonomy: List[Dict[str, Any]] = Field(default_factory=list)
    otolith: List[OtolithRecordSchema] = Field(default_factory=list)
    edna: List[Dict[str, Any]] = Field(default_factory=list)
    biodiversity: List[Dict[str, Any]] = Field(default_factory=list)

class LocationSearchResultsSchema(BaseModel):
    oceanographic: List[Dict[str, Any]] = Field(default_factory=list)
    taxonomy: List[Dict[str, Any]] = Field(default_factory=list)
    biodiversity: List[Dict[str, Any]] = Field(default_factory=list)
    otolith: List[OtolithRecordSchema] = Field(default_factory=list)

class SearchQuerySchema(BaseModel):
    species_name: Optional[str] = Field(None, description="Species name for search")
    latitude: Optional[float] = Field(None, description="Search latitude")
    longitude: Optional[float] = Field(None, description="Search longitude")
    radius_km: Optional[float] = Field(50, description="Search radius in kilometers")

class ExportRequestSchema(BaseModel):
    type: str = Field("csv", description="Export format (csv, json)")
    data_type: str = Field(..., description="Type of data to export")
    query: Dict[str, Any] = Field(..., description="Query parameters")

class CrossDomainResponseSchema(BaseModel):
    status: str = Field(..., description="Response status")
    data: Optional[Any] = Field(None, description="Response data")
    error: Optional[str] = Field(None, description="Error message if any")
    timestamp: Optional[str] = Field(None, description="Response timestamp")

class DatasetListResponseSchema(CrossDomainResponseSchema):
    data: List[DatasetSchema]
    total: int = Field(..., description="Total number of datasets")
    limit: int = Field(..., description="Query limit")
    offset: int = Field(..., description="Query offset")

class SpeciesSearchResponseSchema(CrossDomainResponseSchema):
    query: str = Field(..., description="Search query")
    data: Dict[str, SpeciesSearchResultsSchema]

class LocationSearchResponseSchema(CrossDomainResponseSchema):
    query: SearchQuerySchema
    data: Dict[str, LocationSearchResultsSchema]

class OtolithGalleryResponseSchema(CrossDomainResponseSchema):
    data: List[OtolithRecordSchema]
    total: int = Field(..., description="Total number of otoliths")
    limit: int = Field(..., description="Query limit")
    offset: int = Field(..., description="Query offset")

class RelatedDatasetsResponseSchema(CrossDomainResponseSchema):
    primary_dataset: str = Field(..., description="Primary dataset ID")
    data: Dict[str, List[DatasetSchema]]

class HealthCheckResponseSchema(BaseModel):
    status: str = Field(..., description="Overall health status")
    services: Dict[str, str] = Field(..., description="Individual service statuses")
    timestamp: str = Field(..., description="Health check timestamp")
    error: Optional[str] = Field(None, description="Error message if any")

class ExportResponseSchema(CrossDomainResponseSchema):
    export_type: str = Field(..., description="Export format")
    download_url: str = Field(..., description="Download URL for exported data")

# Validation schemas for data transformation
class OasisDatasetValidationSchema(BaseModel):
    id: Optional[Union[str, int]] = None
    title: Optional[str] = None
    type: Optional[str] = None
    status: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None
    spatial_coverage: Optional[Dict[str, Any]] = None
    temporal_coverage: Optional[Dict[str, Any]] = None

class CrossdomainDatasetValidationSchema(BaseModel):
    dataset_id: str
    title: str
    domain: str
    spatial_coverage: Optional[Dict[str, Any]] = None
    temporal_coverage: Optional[Dict[str, Any]] = None
    processing_status: Optional[Dict[str, Any]] = None

class OasisOtolithValidationSchema(BaseModel):
    otolith_id: Optional[str] = None
    scientific_name: Optional[str] = None
    family: Optional[str] = None
    storage_path: Optional[str] = None
    original_image_url: Optional[str] = None
    lat: Optional[Union[float, str]] = None
    lon: Optional[Union[float, str]] = None
    collection_date: Optional[str] = None
    locality: Optional[str] = None

class CrossdomainOtolithValidationSchema(BaseModel):
    otolithID: str
    scientific_name: str
    family: str
    image_url: str
    detail_url: Optional[str] = None
    decimalLatitude: Union[float, str]
    decimalLongitude: Union[float, str]
    Locality: Optional[str] = None