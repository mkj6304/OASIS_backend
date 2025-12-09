from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Dict, Any, List
from datetime import datetime


app = FastAPI(title="CMLRE Metadata Analyzer API", version="1.0.0")

app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_credentials=True, allow_methods=["*"], allow_headers=["*"])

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
    spatial_extent: Dict = None
    temporal_extent: Dict = None
    processing_status: str
    generated_at: str

DOMAIN_PROFILES = {
    "oceanographic": {"attributes": ["latitude", "longitude", "depth", "temperature", "salinity"], "applications": ["Climate monitoring", "Ecosystem assessment"], "related": ["taxonomy", "edna"]},
    "taxonomy": {"attributes": ["scientific_name", "family", "genus"], "applications": ["Species inventory", "Conservation"], "related": ["oceanographic", "edna"]},
    "edna": {"attributes": ["sequence_id", "sequence_length"], "applications": ["Non-invasive monitoring"], "related": ["taxonomy", "oceanographic"]},
    "biodiversity": {"attributes": ["species_richness", "diversity"], "applications": ["Ecosystem health"], "related": ["taxonomy", "oceanographic"]}
}

def analyze_metadata(metadata: Dict[str, Any]) -> DatasetAnalysis:
    dataset_id = metadata.get("dataset_id", "unknown")
    domain = metadata.get("domain", "unknown")
    title = metadata.get("title", "Untitled")
    profile = DOMAIN_PROFILES.get(domain, DOMAIN_PROFILES["oceanographic"])
    
    spatial = metadata.get("spatial_coverage", {})
    temporal = metadata.get("temporal_coverage", {})
    
    desc = f"{title} contains {domain} data"
    if spatial.get("marine_zone"):
        desc += f" from the {spatial['marine_zone']}"
    
    relationships = {rd: [f"Links via spatial/temporal keys"] for rd in profile["related"]}
    integration = f"Integrates with {', '.join(profile['related'])}"
    
    processing = metadata.get("processing_stages", [])
    proc_status = f"{processing[-1]['stage']}: {processing[-1]['status']}" if processing else "unknown"
    quality = f"Processing: {proc_status}"
    
    recs = []
    if not title: recs.append("Add title")
    if not spatial.get("lat_min"): recs.append("Add spatial coverage")
    if not recs: recs.append("Metadata OK")
    
    return DatasetAnalysis(
        dataset_id=dataset_id, domain=domain, title=title, description=desc,
        key_attributes=profile["attributes"], cross_domain_relationships=relationships,
        research_applications=profile["applications"], integration_potential=integration,
        data_quality_summary=quality, recommendations=recs, spatial_extent=spatial,
        temporal_extent=temporal, processing_status=proc_status, generated_at=datetime.utcnow().isoformat()
    )

@app.get("/")
def root():
    return {"service": "CMLRE Analyzer", "version": "1.0.0", "status": "online"}

@app.post("/analyze", response_model=DatasetAnalysis)
def analyze(request: MetadataInput):
    try:
        return analyze_metadata(request.metadata)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/domains")
def get_domains():
    return {"domains": [{"name": n, "description": f"{n.capitalize()} domain", "attributes": p["attributes"][:5], "applications": p["applications"]} for n, p in DOMAIN_PROFILES.items()]}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8002)
