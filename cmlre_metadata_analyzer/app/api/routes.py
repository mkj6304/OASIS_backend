from fastapi import APIRouter, HTTPException, UploadFile, File
from app.models.schemas import MetadataInput, DatasetAnalysis
from app.services.analyzer import MetadataAnalyzerService
import json

router = APIRouter()

@router.post("/analyze", response_model=DatasetAnalysis, tags=["Analysis"])
async def analyze_metadata(request: MetadataInput):
    try:
        return await MetadataAnalyzerService.analyze(request.metadata)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/analyze/file", tags=["Analysis"])
async def analyze_file(file: UploadFile = File(...)):
    try:
        content = await file.read()
        metadata = json.loads(content)
        return await MetadataAnalyzerService.analyze(metadata)
    except json.JSONDecodeError:
        raise HTTPException(status_code=400, detail="Invalid JSON")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/domains", tags=["Reference"])
async def get_domains():
    from app.domain import ANALYZERS
    
    domains = []
    for name, analyzer_class in ANALYZERS.items():
        analyzer = analyzer_class()
        domains.append({
            "name": analyzer.profile.name,
            "description": analyzer.profile.description,
            "attributes": analyzer.profile.typical_attributes[:5],
            "applications": analyzer.profile.research_applications[:3]
        })
    
    return {"domains": domains}
