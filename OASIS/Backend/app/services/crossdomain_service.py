# app/services/crossdomain_service.py
"""
Cross-Domain Marine Data Integration Service
Integrates OASIS data with external crossdomain API for comprehensive marine research
"""

import asyncio
import httpx
import json
import os
from typing import Dict, List, Optional, Any, Union
from datetime import datetime, timedelta
from dataclasses import dataclass
from enum import Enum
import logging
from app.database import supabase

logger = logging.getLogger(__name__)

class DataDomain(str, Enum):
    OCEANOGRAPHIC = "oceanographic"
    TAXONOMY = "taxonomy"
    EDNA = "edna"
    BIODIVERSITY = "biodiversity"
    OTOLITH = "otolith"

@dataclass
class SpatialCoverage:
    lat_min: float
    lat_max: float
    lon_min: float
    lon_max: float
    depth_min: Optional[float] = None
    depth_max: Optional[float] = None
    marine_zone: Optional[str] = None

@dataclass
class TemporalCoverage:
    start_time: str
    end_time: Optional[str] = None
    duration_days: Optional[float] = None

@dataclass
class Dataset:
    dataset_id: str
    title: str
    domain: DataDomain
    spatial_coverage: Optional[SpatialCoverage]
    temporal_coverage: Optional[TemporalCoverage]
    processing_status: Optional[str]
    metadata: Dict[str, Any]
    source: str  # 'oasis' or 'crossdomain'

@dataclass
class OtolithRecord:
    otolith_id: str
    scientific_name: str
    family: str
    image_url: str
    detail_url: str
    latitude: float
    longitude: float
    collection_date: str
    locality: str
    source: str

@dataclass
class SearchResults:
    species: Dict[str, List[Any]]
    location: Dict[str, List[Any]]

class CacheManager:
    """Simple in-memory cache with TTL support"""

    def __init__(self):
        self._cache = {}
        self._timestamps = {}
        self.default_ttl = 300  # 5 minutes

    def get(self, key: str) -> Optional[Any]:
        if key not in self._cache:
            return None

        if self._is_expired(key):
            self._remove(key)
            return None

        return self._cache[key]

    def set(self, key: str, value: Any, ttl: Optional[int] = None) -> None:
        ttl = ttl or self.default_ttl
        self._cache[key] = value
        self._timestamps[key] = datetime.now() + timedelta(seconds=ttl)

    def _is_expired(self, key: str) -> bool:
        return datetime.now() > self._timestamps.get(key, datetime.min)

    def _remove(self, key: str) -> None:
        self._cache.pop(key, None)
        self._timestamps.pop(key, None)

    def invalidate_pattern(self, pattern: str) -> None:
        keys_to_remove = [k for k in self._cache.keys() if pattern in k]
        for key in keys_to_remove:
            self._remove(key)

class DataTransformer:
    """Transforms data between OASIS and crossdomain formats"""

    @staticmethod
    def transform_oasis_dataset(oasis_data: Dict[str, Any]) -> Dataset:
        """Convert OASIS data format to unified Dataset format"""
        return Dataset(
            dataset_id=f"oasis_{oasis_data.get('id', 'unknown')}",
            title=oasis_data.get('title', 'Untitled OASIS Dataset'),
            domain=DataTransformer._map_oasis_domain(oasis_data.get('type', 'unknown')),
            spatial_coverage=DataTransformer._extract_spatial_coverage(oasis_data),
            temporal_coverage=DataTransformer._extract_temporal_coverage(oasis_data),
            processing_status=oasis_data.get('status', 'unknown'),
            metadata=oasis_data.get('metadata', {}),
            source='oasis'
        )

    @staticmethod
    def transform_crossdomain_dataset(crossdomain_data: Dict[str, Any]) -> Dataset:
        """Convert crossdomain data format to unified Dataset format"""
        spatial = crossdomain_data.get('spatial_coverage', {})
        temporal = crossdomain_data.get('temporal_coverage', {})

        return Dataset(
            dataset_id=f"crossdomain_{crossdomain_data.get('dataset_id', 'unknown')}",
            title=crossdomain_data.get('title', 'Untitled Dataset'),
            domain=DataDomain(crossdomain_data.get('domain', 'unknown')),
            spatial_coverage=SpatialCoverage(**spatial) if spatial else None,
            temporal_coverage=TemporalCoverage(**temporal) if temporal else None,
            processing_status=crossdomain_data.get('processing_status', {}).get('status'),
            metadata=crossdomain_data,
            source='crossdomain'
        )

    @staticmethod
    def transform_oasis_otolith(oasis_otolith: Dict[str, Any]) -> OtolithRecord:
        """Convert OASIS otolith data to unified format"""
        return OtolithRecord(
            otolith_id=oasis_otolith.get('otolith_id', ''),
            scientific_name=oasis_otolith.get('scientific_name', ''),
            family=oasis_otolith.get('family', ''),
            image_url=oasis_otolith.get('storage_path') or oasis_otolith.get('original_image_url', ''),
            detail_url=f"#/otolith/{oasis_otolith.get('otolith_id', '')}",
            latitude=float(oasis_otolith.get('lat', 0)),
            longitude=float(oasis_otolith.get('lon', 0)),
            collection_date=oasis_otolith.get('collection_date', ''),
            locality=oasis_otolith.get('locality', ''),
            source='oasis'
        )

    @staticmethod
    def transform_crossdomain_otolith(crossdomain_otolith: Dict[str, Any]) -> OtolithRecord:
        """Convert crossdomain otolith data to unified format"""
        return OtolithRecord(
            otolith_id=crossdomain_otolith.get('otolithID', ''),
            scientific_name=crossdomain_otolith.get('scientific_name', ''),
            family=crossdomain_otolith.get('family', ''),
            image_url=crossdomain_otolith.get('image_url', ''),
            detail_url=crossdomain_otolith.get('detail_url', ''),
            latitude=float(crossdomain_otolith.get('decimalLatitude', 0)),
            longitude=float(crossdomain_otolith.get('decimalLongitude', 0)),
            collection_date=crossdomain_otolith.get('Collection Date', ''),
            locality=crossdomain_otolith.get('Locality', ''),
            source='crossdomain'
        )

    @staticmethod
    def _map_oasis_domain(oasis_type: str) -> DataDomain:
        """Map OASIS data types to standard domains"""
        mapping = {
            'ocean': DataDomain.OCEANOGRAPHIC,
            'oceanographic': DataDomain.OCEANOGRAPHIC,
            'taxonomy': DataDomain.TAXONOMY,
            'otolith': DataDomain.OTOLITH,
            'edna': DataDomain.EDNA,
            'biodiversity': DataDomain.BIODIVERSITY
        }
        return mapping.get(oasis_type.lower(), DataDomain.OCEANOGRAPHIC)

    @staticmethod
    def _extract_spatial_coverage(data: Dict[str, Any]) -> Optional[SpatialCoverage]:
        """Extract spatial coverage from OASIS data"""
        if 'spatial_coverage' in data:
            spatial = data['spatial_coverage']
            return SpatialCoverage(
                lat_min=spatial.get('lat_min', 0),
                lat_max=spatial.get('lat_max', 0),
                lon_min=spatial.get('lon_min', 0),
                lon_max=spatial.get('lon_max', 0),
                depth_min=spatial.get('depth_min'),
                depth_max=spatial.get('depth_max'),
                marine_zone=spatial.get('marine_zone')
            )
        return None

    @staticmethod
    def _extract_temporal_coverage(data: Dict[str, Any]) -> Optional[TemporalCoverage]:
        """Extract temporal coverage from OASIS data"""
        if 'temporal_coverage' in data:
            temporal = data['temporal_coverage']
            return TemporalCoverage(
                start_time=temporal.get('start_time', ''),
                end_time=temporal.get('end_time'),
                duration_days=temporal.get('duration_days')
            )
        return None

class CrossDomainService:
    """Main service for cross-domain marine data integration"""

    def __init__(self, crossdomain_api_url: Optional[str] = None):
        self.crossdomain_api_url = crossdomain_api_url or os.getenv(
            "CROSSDOMAIN_API_URL", "http://localhost:5000/api"
        )
        self.cache = CacheManager()
        self.transformer = DataTransformer()
        self.session = None

    async def __aenter__(self):
        self.session = httpx.AsyncClient(timeout=10)
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.session:
            await self.session.close()
            self.session = None

    async def _make_request(self, endpoint: str, params: Optional[Dict] = None) -> Optional[Dict]:
        """Make HTTP request to crossdomain API with error handling"""
        if not self.session:
            self.session = httpx.AsyncClient(timeout=10)

        try:
            url = f"{self.crossdomain_api_url}{endpoint}"
            response = await self.session.get(url, params=params)
            if response.status_code == 200:
                return response.json()
            logger.error(f"CrossDomain API error: {response.status_code} for {url}")
            return None
        except httpx.TimeoutException:
            logger.error(f"Timeout calling crossdomain API: {endpoint}")
            return None
        except Exception as e:
            logger.error(f"Error calling crossdomain API: {e}")
            return None

    def _get_oasis_summary(self) -> Dict[str, Any]:
        """Get summary statistics from OASIS database"""
        try:
            # Get dataset counts by domain
            ocean_count = len(supabase.table("ocean_data").select("*", count="exact").execute().data)
            taxonomy_count = len(supabase.table("taxonomy_data").select("*", count="exact").execute().data)
            otolith_count = len(supabase.table("otolith_data").select("*", count="exact").execute().data)

            return {
                'total_datasets': ocean_count + taxonomy_count + otolith_count,
                'otolith_records': otolith_count,
                'spatial_coverage_available': ocean_count + otolith_count,  # Assuming these have coordinates
                'temporal_coverage_available': ocean_count,  # Assuming ocean data has timestamps
                'by_domain': {
                    'oceanographic': ocean_count,
                    'taxonomy': taxonomy_count,
                    'otolith': otolith_count,
                    'edna': 0,  # Not implemented in OASIS yet
                    'biodiversity': 0  # Not implemented in OASIS yet
                }
            }
        except Exception as e:
            logger.error(f"Error getting OASIS summary: {e}")
            return {
                'total_datasets': 0,
                'otolith_records': 0,
                'spatial_coverage_available': 0,
                'temporal_coverage_available': 0,
                'by_domain': {}
            }

    async def get_summary(self) -> Dict[str, Any]:
        """Get combined summary statistics from both OASIS and crossdomain"""
        cache_key = "crossdomain_summary"
        cached = self.cache.get(cache_key)
        if cached:
            return cached

        # Get data from both sources
        oasis_summary = self._get_oasis_summary()
        crossdomain_summary = await self._make_request("/summary") or {}

        # Merge summaries
        merged_summary = {
            'total_datasets': oasis_summary.get('total_datasets', 0) + crossdomain_summary.get('total_datasets', 0),
            'otolith_records': oasis_summary.get('otolith_records', 0) + crossdomain_summary.get('otolith_records', 0),
            'spatial_coverage_available': oasis_summary.get('spatial_coverage_available', 0) + crossdomain_summary.get('spatial_coverage_available', 0),
            'temporal_coverage_available': oasis_summary.get('temporal_coverage_available', 0) + crossdomain_summary.get('temporal_coverage_available', 0),
            'by_domain': self._merge_domain_counts(
                oasis_summary.get('by_domain', {}),
                crossdomain_summary.get('by_domain', {})
            ),
            'integration_keys': crossdomain_summary.get('integration_keys', [])
        }

        self.cache.set(cache_key, merged_summary, 300)  # Cache for 5 minutes
        return merged_summary

    def _merge_domain_counts(self, oasis_domains: Dict, crossdomain_domains: Dict) -> Dict:
        """Merge domain counts from both sources"""
        all_domains = set(oasis_domains.keys()) | set(crossdomain_domains.keys())
        merged = {}

        for domain in all_domains:
            merged[domain] = oasis_domains.get(domain, 0) + crossdomain_domains.get(domain, 0)

        return merged

    async def get_datasets_by_domain(self, domain: str, limit: int = 100, offset: int = 0) -> List[Dataset]:
        """Get datasets from both OASIS and crossdomain for a specific domain"""
        cache_key = f"datasets_{domain}_{limit}_{offset}"
        cached = self.cache.get(cache_key)
        if cached:
            return cached

        datasets = []

        # Get OASIS datasets
        oasis_datasets = self._get_oasis_datasets_by_domain(domain, limit, offset)
        datasets.extend(oasis_datasets)

        # Get crossdomain datasets
        crossdomain_data = await self._make_request(f"/datasets/{domain}")
        if crossdomain_data:
            for item in crossdomain_data[:limit]:  # Apply limit
                datasets.append(self.transformer.transform_crossdomain_dataset(item))

        self.cache.set(cache_key, datasets, 180)  # Cache for 3 minutes
        return datasets

    def _get_oasis_datasets_by_domain(self, domain: str, limit: int, offset: int) -> List[Dataset]:
        """Get datasets from OASIS database by domain"""
        datasets = []

        try:
            if domain == "oceanographic":
                # Get ocean data summary
                result = supabase.table("ocean_data").select("*").limit(limit).offset(offset).execute()
                for row in result.data:
                    datasets.append(Dataset(
                        dataset_id=f"oasis_ocean_{row.get('id', 'unknown')}",
                        title=f"Ocean Data - {row.get('locality', 'Unknown Location')}",
                        domain=DataDomain.OCEANOGRAPHIC,
                        spatial_coverage=SpatialCoverage(
                            lat_min=row.get('lat', 0),
                            lat_max=row.get('lat', 0),
                            lon_min=row.get('lon', 0),
                            lon_max=row.get('lon', 0)
                        ) if row.get('lat') and row.get('lon') else None,
                        temporal_coverage=TemporalCoverage(
                            start_time=row.get('datetime', '')
                        ) if row.get('datetime') else None,
                        processing_status='completed',
                        metadata=row,
                        source='oasis'
                    ))

            elif domain == "taxonomy":
                result = supabase.table("taxonomy_data").select("*").limit(limit).offset(offset).execute()
                for row in result.data:
                    datasets.append(Dataset(
                        dataset_id=f"oasis_taxonomy_{row.get('id', 'unknown')}",
                        title=f"Taxonomy - {row.get('scientific_name', 'Unknown Species')}",
                        domain=DataDomain.TAXONOMY,
                        spatial_coverage=SpatialCoverage(
                            lat_min=row.get('lat', 0),
                            lat_max=row.get('lat', 0),
                            lon_min=row.get('lon', 0),
                            lon_max=row.get('lon', 0)
                        ) if row.get('lat') and row.get('lon') else None,
                        temporal_coverage=None,
                        processing_status='completed',
                        metadata=row,
                        source='oasis'
                    ))

            elif domain == "otolith":
                result = supabase.table("otolith_data").select("*").limit(limit).offset(offset).execute()
                for row in result.data:
                    datasets.append(Dataset(
                        dataset_id=f"oasis_otolith_{row.get('otolith_id', 'unknown')}",
                        title=f"Otolith - {row.get('scientific_name', 'Unknown Species')}",
                        domain=DataDomain.OTOLITH,
                        spatial_coverage=SpatialCoverage(
                            lat_min=row.get('lat', 0),
                            lat_max=row.get('lat', 0),
                            lon_min=row.get('lon', 0),
                            lon_max=row.get('lon', 0)
                        ) if row.get('lat') and row.get('lon') else None,
                        temporal_coverage=None,
                        processing_status='completed',
                        metadata=row,
                        source='oasis'
                    ))

        except Exception as e:
            logger.error(f"Error getting OASIS datasets for domain {domain}: {e}")

        return datasets

    async def search_by_species(self, species_name: str) -> SearchResults:
        """Search for species data across both OASIS and crossdomain"""
        cache_key = f"species_search_{species_name.lower().replace(' ', '_')}"
        cached = self.cache.get(cache_key)
        if cached:
            return cached

        results = SearchResults(
            species={
                'taxonomy': [],
                'otolith': [],
                'edna': [],
                'biodiversity': []
            },
            location={}
        )

        # Search OASIS data
        oasis_results = self._search_oasis_by_species(species_name)

        # Search crossdomain data
        crossdomain_results = await self._make_request("/search/species", {"name": species_name})

        # Merge results
        if oasis_results:
            results.species['taxonomy'].extend(oasis_results.get('taxonomy', []))
            results.species['otolith'].extend(oasis_results.get('otolith', []))

        if crossdomain_results:
            results.species['taxonomy'].extend(crossdomain_results.get('taxonomy', []))
            results.species['otolith'].extend(crossdomain_results.get('otolith', []))
            results.species['edna'].extend(crossdomain_results.get('edna', []))
            results.species['biodiversity'].extend(crossdomain_results.get('biodiversity', []))

        self.cache.set(cache_key, results, 300)
        return results

    def _search_oasis_by_species(self, species_name: str) -> Dict[str, List]:
        """Search OASIS database for species data"""
        results = {'taxonomy': [], 'otolith': []}

        try:
            # Search taxonomy data
            taxonomy_result = supabase.table("taxonomy_data").select("*").ilike("scientific_name", f"%{species_name}%").execute()
            results['taxonomy'] = taxonomy_result.data

            # Search otolith data
            otolith_result = supabase.table("otolith_data").select("*").ilike("scientific_name", f"%{species_name}%").execute()
            results['otolith'] = [self.transformer.transform_oasis_otolith(row).__dict__ for row in otolith_result.data]

        except Exception as e:
            logger.error(f"Error searching OASIS for species {species_name}: {e}")

        return results

    async def search_by_location(self, lat: float, lon: float, radius_km: float = 50) -> SearchResults:
        """Search for datasets within geographic radius"""
        cache_key = f"location_search_{lat}_{lon}_{radius_km}"
        cached = self.cache.get(cache_key)
        if cached:
            return cached

        results = SearchResults(
            species={},
            location={
                'oceanographic': [],
                'taxonomy': [],
                'biodiversity': [],
                'otolith': []
            }
        )

        # Search OASIS data
        oasis_results = self._search_oasis_by_location(lat, lon, radius_km)

        # Search crossdomain data
        crossdomain_results = await self._make_request("/search/location", {
            "lat": lat,
            "lon": lon,
            "radius": radius_km
        })

        # Merge results
        if oasis_results:
            for domain in results.location:
                results.location[domain].extend(oasis_results.get(domain, []))

        if crossdomain_results:
            for domain in results.location:
                results.location[domain].extend(crossdomain_results.get(domain, []))

        self.cache.set(cache_key, results, 300)
        return results

    def _search_oasis_by_location(self, lat: float, lon: float, radius_km: float) -> Dict[str, List]:
        """Search OASIS database by location (simplified bounding box)"""
        results = {'oceanographic': [], 'taxonomy': [], 'otolith': []}

        # Simple bounding box calculation (approximate)
        lat_delta = radius_km / 111.0  # Rough conversion: 1 degree ≈ 111 km
        lon_delta = radius_km / (111.0 * abs(lat) if lat != 0 else 111.0)

        lat_min, lat_max = lat - lat_delta, lat + lat_delta
        lon_min, lon_max = lon - lon_delta, lon + lon_delta

        try:
            # Search ocean data
            ocean_result = supabase.table("ocean_data").select("*").gte("lat", lat_min).lte("lat", lat_max).gte("lon", lon_min).lte("lon", lon_max).execute()
            results['oceanographic'] = ocean_result.data

            # Search otolith data
            otolith_result = supabase.table("otolith_data").select("*").gte("lat", lat_min).lte("lat", lat_max).gte("lon", lon_min).lte("lon", lon_max).execute()
            results['otolith'] = [self.transformer.transform_oasis_otolith(row).__dict__ for row in otolith_result.data]

        except Exception as e:
            logger.error(f"Error searching OASIS by location: {e}")

        return results

    async def get_otolith_gallery(self, limit: int = 50, offset: int = 0) -> List[OtolithRecord]:
        """Get otolith records from both OASIS and crossdomain"""
        cache_key = f"otolith_gallery_{limit}_{offset}"
        cached = self.cache.get(cache_key)
        if cached:
            return cached

        otoliths = []

        # Get OASIS otoliths
        try:
            result = supabase.table("otolith_data").select("*").limit(limit//2).offset(offset).execute()
            for row in result.data:
                otoliths.append(self.transformer.transform_oasis_otolith(row))
        except Exception as e:
            logger.error(f"Error getting OASIS otoliths: {e}")

        # Get crossdomain otoliths
        crossdomain_data = await self._make_request("/otolith/all", {"limit": limit//2, "offset": offset})
        if crossdomain_data and crossdomain_data.get('data'):
            for item in crossdomain_data['data']:
                otoliths.append(self.transformer.transform_crossdomain_otolith(item))

        self.cache.set(cache_key, otoliths, 300)
        return otoliths

    async def find_related_datasets(self, dataset_id: str) -> Dict[str, List[Dataset]]:
        """Find datasets related to the given dataset across domains"""
        # Determine if dataset is from OASIS or crossdomain
        if dataset_id.startswith('oasis_'):
            return await self._find_related_from_oasis(dataset_id)
        else:
            return await self._find_related_from_crossdomain(dataset_id)

    async def _find_related_from_oasis(self, dataset_id: str) -> Dict[str, List[Dataset]]:
        """Find datasets related to an OASIS dataset"""
        # This is a simplified implementation
        # In practice, you'd implement spatial/temporal overlap calculations
        related = {
            'oceanographic': [],
            'taxonomy': [],
            'edna': [],
            'biodiversity': [],
            'otolith': []
        }

        # Get some related datasets from crossdomain API
        crossdomain_summary = await self._make_request("/summary")
        if crossdomain_summary:
            for domain in related.keys():
                datasets = await self.get_datasets_by_domain(domain, limit=5)
                related[domain] = [d for d in datasets if d.source == 'crossdomain'][:3]

        return related

    async def _find_related_from_crossdomain(self, dataset_id: str) -> Dict[str, List[Dataset]]:
        """Find datasets related to a crossdomain dataset"""
        crossdomain_id = dataset_id.replace('crossdomain_', '')
        related_data = await self._make_request(f"/related/{crossdomain_id}")

        if not related_data:
            return {}

        related_datasets = related_data.get('related_datasets', {})
        result = {}

        for domain, datasets in related_datasets.items():
            result[domain] = [self.transformer.transform_crossdomain_dataset(d) for d in datasets]

        return result

# Global service instance
crossdomain_service = CrossDomainService()
