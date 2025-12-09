from .base import BaseDomainAnalyzer
from .oceanographic import OceanographicAnalyzer
from .taxonomy import TaxonomyAnalyzer
from .edna import EdnaAnalyzer
from .biodiversity import BiodiversityAnalyzer

ANALYZERS = {
    "oceanographic": OceanographicAnalyzer,
    "taxonomy": TaxonomyAnalyzer,
    "edna": EdnaAnalyzer,
    "biodiversity": BiodiversityAnalyzer
}

def get_analyzer(domain: str):
    analyzer_class = ANALYZERS.get(domain)
    if not analyzer_class:
        raise ValueError(f"Unknown domain: {domain}")
    return analyzer_class()
