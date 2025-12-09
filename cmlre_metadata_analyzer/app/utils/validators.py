from typing import Dict, Any, Tuple, List

def validate_metadata(metadata: Dict[str, Any]) -> Tuple[bool, List[str]]:
    errors = []
    
    if not metadata.get("dataset_id"):
        errors.append("Missing dataset_id")
    
    if not metadata.get("domain"):
        errors.append("Missing domain")
    
    valid_domains = ["oceanographic", "taxonomy", "edna", "biodiversity"]
    if metadata.get("domain") not in valid_domains:
        errors.append(f"Invalid domain")
    
    return len(errors) == 0, errors
