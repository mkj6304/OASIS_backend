from typing import Dict, Any, Optional

def parse_spatial_coverage(metadata: Dict[str, Any]) -> Optional[Dict]:
    spatial = metadata.get("spatial_coverage", {})
    return spatial if spatial else None

def parse_temporal_coverage(metadata: Dict[str, Any]) -> Optional[Dict]:
    temporal = metadata.get("temporal_coverage", {})
    return temporal if temporal else None
