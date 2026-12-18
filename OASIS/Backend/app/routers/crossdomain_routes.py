# app/routers/crossdomain_routes.py
"""
Cross-Domain Integration API Routes
Provides endpoints for cross-domain marine data analysis
"""

from fastapi import APIRouter, Query, HTTPException, Depends
from typing import List, Dict, Any, Optional
import asyncio
from app.services.crossdomain_service import crossdomain_service, DataDomain
from app.utils.auth_utils import get_current_user

router = APIRouter(prefix="/crossdomain", tags=["Cross-Domain Integration"])

@router.get("/summary")
async def get_crossdomain_summary(current_user = Depends(get_current_user)):
    """Get summary statistics from both OASIS and crossdomain sources"""
    try:
        async with crossdomain_service as service:
            summary = await service.get_summary()
            return {
                "status": "success",
                "data": summary
            }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error getting summary: {str(e)}")

@router.get("/datasets/{domain}")
async def get_datasets_by_domain(
    domain: DataDomain,
    limit: int = Query(100, ge=1, le=500),
    offset: int = Query(0, ge=0),
    current_user = Depends(get_current_user)
):
    """Get datasets from both OASIS and crossdomain for a specific domain"""
    try:
        async with crossdomain_service as service:
            datasets = await service.get_datasets_by_domain(domain.value, limit, offset)

            # Convert datasets to dict format for JSON response
            datasets_dict = []
            for dataset in datasets:
                dataset_dict = {
                    "dataset_id": dataset.dataset_id,
                    "title": dataset.title,
                    "domain": dataset.domain.value,
                    "source": dataset.source,
                    "processing_status": dataset.processing_status,
                    "metadata": dataset.metadata
                }

                if dataset.spatial_coverage:
                    dataset_dict["spatial_coverage"] = {
                        "lat_min": dataset.spatial_coverage.lat_min,
                        "lat_max": dataset.spatial_coverage.lat_max,
                        "lon_min": dataset.spatial_coverage.lon_min,
                        "lon_max": dataset.spatial_coverage.lon_max,
                        "depth_min": dataset.spatial_coverage.depth_min,
                        "depth_max": dataset.spatial_coverage.depth_max,
                        "marine_zone": dataset.spatial_coverage.marine_zone
                    }

                if dataset.temporal_coverage:
                    dataset_dict["temporal_coverage"] = {
                        "start_time": dataset.temporal_coverage.start_time,
                        "end_time": dataset.temporal_coverage.end_time,
                        "duration_days": dataset.temporal_coverage.duration_days
                    }

                datasets_dict.append(dataset_dict)

            return {
                "status": "success",
                "data": datasets_dict,
                "total": len(datasets_dict),
                "limit": limit,
                "offset": offset
            }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error getting datasets: {str(e)}")

@router.get("/search/species")
async def search_by_species(
    name: str = Query(..., description="Scientific species name"),
    current_user = Depends(get_current_user)
):
    """Search for species data across all domains and sources"""
    try:
        async with crossdomain_service as service:
            results = await service.search_by_species(name)

            return {
                "status": "success",
                "query": name,
                "data": {
                    "species": {
                        "taxonomy": results.species.get('taxonomy', []),
                        "otolith": results.species.get('otolith', []),
                        "edna": results.species.get('edna', []),
                        "biodiversity": results.species.get('biodiversity', [])
                    }
                }
            }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error searching species: {str(e)}")

@router.get("/search/location")
async def search_by_location(
    lat: float = Query(..., description="Latitude"),
    lon: float = Query(..., description="Longitude"),
    radius: float = Query(50, description="Search radius in kilometers"),
    current_user = Depends(get_current_user)
):
    """Search for datasets within a geographic area"""
    try:
        async with crossdomain_service as service:
            results = await service.search_by_location(lat, lon, radius)

            return {
                "status": "success",
                "query": {
                    "latitude": lat,
                    "longitude": lon,
                    "radius_km": radius
                },
                "data": {
                    "location": {
                        "oceanographic": results.location.get('oceanographic', []),
                        "taxonomy": results.location.get('taxonomy', []),
                        "biodiversity": results.location.get('biodiversity', []),
                        "otolith": results.location.get('otolith', [])
                    }
                }
            }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error searching location: {str(e)}")

@router.get("/otolith/gallery")
async def get_otolith_gallery(
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    current_user = Depends(get_current_user)
):
    """Get otolith gallery from both OASIS and crossdomain sources"""
    try:
        async with crossdomain_service as service:
            otoliths = await service.get_otolith_gallery(limit, offset)

            # Convert to dict format
            otoliths_dict = []
            for otolith in otoliths:
                otoliths_dict.append({
                    "otolith_id": otolith.otolith_id,
                    "scientific_name": otolith.scientific_name,
                    "family": otolith.family,
                    "image_url": otolith.image_url,
                    "detail_url": otolith.detail_url,
                    "latitude": otolith.latitude,
                    "longitude": otolith.longitude,
                    "collection_date": otolith.collection_date,
                    "locality": otolith.locality,
                    "source": otolith.source
                })

            return {
                "status": "success",
                "data": otoliths_dict,
                "total": len(otoliths_dict),
                "limit": limit,
                "offset": offset
            }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error getting otolith gallery: {str(e)}")

@router.get("/related/{dataset_id}")
async def get_related_datasets(
    dataset_id: str,
    current_user = Depends(get_current_user)
):
    """Find datasets related to the given dataset across all domains"""
    try:
        async with crossdomain_service as service:
            related = await service.find_related_datasets(dataset_id)

            # Convert to dict format
            related_dict = {}
            for domain, datasets in related.items():
                related_dict[domain] = []
                for dataset in datasets:
                    dataset_dict = {
                        "dataset_id": dataset.dataset_id,
                        "title": dataset.title,
                        "domain": dataset.domain.value,
                        "source": dataset.source,
                        "processing_status": dataset.processing_status
                    }

                    if dataset.spatial_coverage:
                        dataset_dict["spatial_coverage"] = {
                            "lat_min": dataset.spatial_coverage.lat_min,
                            "lat_max": dataset.spatial_coverage.lat_max,
                            "lon_min": dataset.spatial_coverage.lon_min,
                            "lon_max": dataset.spatial_coverage.lon_max
                        }

                    related_dict[domain].append(dataset_dict)

            return {
                "status": "success",
                "primary_dataset": dataset_id,
                "data": related_dict
            }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error finding related datasets: {str(e)}")

@router.get("/domains")
async def get_available_domains(current_user = Depends(get_current_user)):
    """Get list of available data domains"""
    return {
        "status": "success",
        "data": [domain.value for domain in DataDomain]
    }

@router.get("/health")
async def health_check():
    """Health check for crossdomain integration"""
    try:
        async with crossdomain_service as service:
            # Test connection to crossdomain API
            summary = await service._make_request("/health")
            crossdomain_status = "healthy" if summary else "unavailable"

            # Test OASIS database connection
            oasis_summary = service._get_oasis_summary()
            oasis_status = "healthy" if oasis_summary['total_datasets'] >= 0 else "error"

            return {
                "status": "success",
                "services": {
                    "crossdomain_api": crossdomain_status,
                    "oasis_database": oasis_status
                },
                "timestamp": "2024-12-09T12:00:00Z"
            }
    except Exception as e:
        return {
            "status": "error",
            "error": str(e),
            "services": {
                "crossdomain_api": "error",
                "oasis_database": "error"
            }
        }

@router.post("/export")
async def export_data(
    export_request: Dict[str, Any],
    current_user = Depends(get_current_user)
):
    """Export cross-domain analysis results"""
    try:
        export_type = export_request.get("type", "csv")
        data_type = export_request.get("data_type", "species_search")
        query_params = export_request.get("query", {})

        if data_type == "species_search":
            species_name = query_params.get("species_name")
            if not species_name:
                raise HTTPException(status_code=400, detail="Species name required for species search export")

            async with crossdomain_service as service:
                results = await service.search_by_species(species_name)

                # Format for export
                export_data = {
                    "query": species_name,
                    "timestamp": "2024-12-09T12:00:00Z",
                    "results": {
                        "taxonomy_records": len(results.species.get('taxonomy', [])),
                        "otolith_records": len(results.species.get('otolith', [])),
                        "edna_records": len(results.species.get('edna', [])),
                        "biodiversity_records": len(results.species.get('biodiversity', []))
                    },
                    "data": results.species
                }

                return {
                    "status": "success",
                    "export_type": export_type,
                    "data": export_data,
                    "download_url": f"/crossdomain/download/{species_name.replace(' ', '_')}_{export_type}"
                }

        elif data_type == "location_search":
            lat = query_params.get("lat")
            lon = query_params.get("lon")
            radius = query_params.get("radius", 50)

            if lat is None or lon is None:
                raise HTTPException(status_code=400, detail="Latitude and longitude required for location search export")

            async with crossdomain_service as service:
                results = await service.search_by_location(lat, lon, radius)

                export_data = {
                    "query": {"lat": lat, "lon": lon, "radius_km": radius},
                    "timestamp": "2024-12-09T12:00:00Z",
                    "results": {
                        "oceanographic_records": len(results.location.get('oceanographic', [])),
                        "taxonomy_records": len(results.location.get('taxonomy', [])),
                        "biodiversity_records": len(results.location.get('biodiversity', [])),
                        "otolith_records": len(results.location.get('otolith', []))
                    },
                    "data": results.location
                }

                return {
                    "status": "success",
                    "export_type": export_type,
                    "data": export_data,
                    "download_url": f"/crossdomain/download/location_{lat}_{lon}_{export_type}"
                }

        else:
            raise HTTPException(status_code=400, detail="Unsupported data type for export")

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error exporting data: {str(e)}")
