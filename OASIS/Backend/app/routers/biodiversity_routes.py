
# app/routers/biodiversity_routes.py

from fastapi import APIRouter
from fastapi.responses import Response
import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import seaborn as sns
import pandas as pd
import io
from enum import Enum

from app.database import supabase


router = APIRouter(prefix="/biodiversity", tags=["Biodiversity Plots"])


# =========================
# Enum for Swagger Dropdown
# =========================
class PlotType(str, Enum):
    richness_heatmap = "richness_heatmap"
    family_composition = "family_composition"
    rank_abundance = "rank_abundance"
    locality_diversity = "locality_diversity"


# =========================
# Load Otolith Data
# =========================
def load_oto_data():
    res = supabase.table("otolith_data").select("*").execute()

    if not res.data:
        return None

    return pd.DataFrame(res.data)


# =========================
# Biodiversity Plot Routes
# =========================
@router.get("/plots")
def biodiversity_plots(plot: PlotType):

    df = load_oto_data()

    if df is None:
        return {"error": "No Otolith biodiversity data found"}

    # =========================
    # Data Filtering
    # =========================
    if plot == PlotType.richness_heatmap:

        # Only these fields are necessary for species richness.
        df = df[["scientific_name", "lat", "lon"]].copy()

        # Ensure coordinates are numeric.
        df["lat"] = pd.to_numeric(df["lat"], errors="coerce")
        df["lon"] = pd.to_numeric(df["lon"], errors="coerce")

        # Remove records missing species names or coordinates.
        df = df.dropna(
            subset=["scientific_name", "lat", "lon"]
        )

    else:

        required = [
            "scientific_name",
            "family",
            "locality",
            "lat",
            "lon"
        ]

        df = df[required].dropna()

    if df.empty:
        return {
            "error": "Dataset empty or missing required fields"
        }

    # =========================
    # Plot Configuration
    # =========================
    plt.figure(figsize=(10, 6), dpi=200)
    sns.set_style("whitegrid")

    # =========================
    # 1. Species Richness
    # =========================
    if plot == PlotType.richness_heatmap:

        # Calculate unique species at each coordinate.
        richness = (
            df.groupby(["lat", "lon"])["scientific_name"]
            .nunique()
            .reset_index(name="species_richness")
        )

        # Plot actual numerical coordinates.
        scatter = plt.scatter(
            richness["lon"],
            richness["lat"],
            c=richness["species_richness"],
            cmap="viridis",
            marker="s",
            s=180,
            edgecolors="black",
            linewidths=0.3
        )

        plt.colorbar(
            scatter,
            label="Unique Species Count"
        )

        plt.xlabel("Longitude")
        plt.ylabel("Latitude")

        plt.title(
            "Species Richness at Sampling Locations"
        )

        plt.grid(alpha=0.3)

    # =========================
    # 2. Family Composition
    # =========================
    elif plot == PlotType.family_composition:

        fam_counts = df["family"].value_counts()

        plt.pie(
            fam_counts.values,
            labels=fam_counts.index,
            autopct="%1.1f%%",
            startangle=90
        )

        plt.title("Family Composition (%)")

    # =========================
    # 3. Rank Abundance
    # =========================
    elif plot == PlotType.rank_abundance:

        counts = df["scientific_name"].value_counts()

        plt.plot(
            range(1, len(counts) + 1),
            counts.values,
            marker="o"
        )

        plt.yscale("log")
        plt.xlabel("Species Rank")
        plt.ylabel("Abundance (Log Scale)")

        plt.title(
            "Rank-Abundance (Dominance vs Rarity)"
        )

    # =========================
    # 4. Locality Diversity
    # =========================
    elif plot == PlotType.locality_diversity:

        richness = (
            df.groupby("locality")["scientific_name"]
            .nunique()
        )

        richness.sort_values(
            ascending=False
        ).plot(
            kind="bar",
            color="#4B8BBE"
        )

        plt.ylabel("Unique Species Count")
        plt.title("Species Richness per Locality")

    # =========================
    # Generate PNG Response
    # =========================
    buf = io.BytesIO()

    plt.tight_layout()

    plt.savefig(
        buf,
        format="png",
        dpi=220
    )

    plt.close()

    buf.seek(0)

    return Response(
        content=buf.getvalue(),
        media_type="image/png"
    )
