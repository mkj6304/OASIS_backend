
from packages.ocean_etl.classifier import (
    FisheriesClassifier,
    ClassificationEvidence
)

classifier = FisheriesClassifier()

def test(headers, expected):
    evidence = ClassificationEvidence(
        file_extension=".csv",
        header_tokens=headers
    )

    score, reasoning = classifier.classify(
        "sample.csv",
        evidence
    )

    print("\nHeaders:", headers)
    print("Score:", score)
    print("Reasoning:", reasoning)

    if expected == "not_fisheries":
        assert score == 0.0
    else:
        assert score > 0.0


# Biodiversity: must not be classified as fisheries.
test(
    ["date", "species", "taxon", "abundance",
     "latitude", "longitude"],
    "not_fisheries"
)

# Genuine fisheries catch dataset.
test(
    ["species", "catch_weight_kg", "landing_date"],
    "fisheries"
)

# Genuine fishing effort dataset.
test(
    ["vessel_id", "trip_id", "gear_type", "effort_hours"],
    "fisheries"
)

# Biological observations alone are ambiguous.
test(
    ["species", "length", "weight", "date"],
    "not_fisheries"
)

print("\nAll classifier tests passed.")
