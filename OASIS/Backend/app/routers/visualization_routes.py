
from fastapi import APIRouter, UploadFile, File, Query, HTTPException
from fastapi.responses import HTMLResponse
import pandas as pd
import plotly.express as px
import os

from app.database import supabase

router = APIRouter(prefix="/visualize", tags=["Visualization"])


# ===============================
# Local upload storage directory
# Kept for compatibility with existing upload endpoint
# ===============================
BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(__file__)))
UPLOAD_DIR = os.path.join(BASE_DIR, "uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)

print("USING UPLOAD_DIR:", UPLOAD_DIR)


# ===============================
# PARAMETERS & UNITS
# ===============================
PARAMETERS = [
    "DIC",
    "MLD",
    "PCO2_ORIGINAL",
    "CHL",
    "NO3",
    "SSS",
    "SST",
    "DEVIANT_UNCERTAINTY"
]

UNITS = {
    "DIC": "milimole/m3",
    "MLD": "m",
    "PCO2_ORIGINAL": "micro_atm",
    "CHL": "kg/m3",
    "NO3": "milimole/m3",
    "SSS": "PSU",
    "SST": "deg C",
    "DEVIANT_UNCERTAINTY": "micro atm"
}

RANGE_LIMITS = {
    "DIC": (1950, 2100),
    "MLD": (0, 100),
    "PCO2_ORIGINAL": (250, 550),
    "CHL": (5e-8, 4e-7),
    "NO3": (0.00, 0.06),
    "SSS": (30, 40),
    "SST": (20, 35),
    "DEVIANT_UNCERTAINTY": (0, 5)
}


# ==========================================
# LOAD OCEAN DATA FROM SUPABASE
# ==========================================
def load_ocean_data(parameter: str):

    parameter_column = parameter.lower()

    # Fetch only the columns needed for this visualization.
    selected_columns = f"lat,lon,{parameter_column}"

    batch_size = 1000
    offset = 0
    all_rows = []

    try:
        while True:

            response = (
                supabase
                .table("ocean_data")
                .select(selected_columns)
                .range(offset, offset + batch_size - 1)
                .execute()
            )

            rows = response.data or []

            if not rows:
                break

            all_rows.extend(rows)

            print(
                f"Fetched {len(rows)} ocean records "
                f"(total: {len(all_rows)})"
            )

            if len(rows) < batch_size:
                break

            offset += batch_size

        if not all_rows:
            return None

        df = pd.DataFrame(all_rows)

        # Convert database column names to existing visualization names.
        df.rename(
            columns={
                "lat": "LAT",
                "lon": "LON",
                parameter_column: parameter
            },
            inplace=True
        )

        # Ensure numeric values.
        for column in ["LAT", "LON", parameter]:
            df[column] = pd.to_numeric(
                df[column],
                errors="coerce"
            )

        df.dropna(
            subset=["LAT", "LON", parameter],
            inplace=True
        )

        print(
            f"Successfully loaded {len(df)} valid records "
            f"from Supabase for {parameter}"
        )

        return df if not df.empty else None

    except Exception as e:
        print("SUPABASE OCEAN DATA ERROR:", str(e))
        raise HTTPException(
            status_code=502,
            detail=f"Unable to fetch ocean data from Supabase: {str(e)}"
        )


# ===================================
# EXISTING UPLOAD ENDPOINT
# Kept for backward compatibility
# ===================================
@router.post("/upload")
async def upload_ocean_dataset(file: UploadFile = File(...)):

    if not file.filename.lower().endswith(".csv"):
        return {"status": "error", "detail": "Upload CSV only"}

    file_path = os.path.join(UPLOAD_DIR, os.path.basename(file.filename))

    with open(file_path, "wb") as buffer:
        buffer.write(await file.read())

    return HTMLResponse(
        f"""
        <h3>File '{os.path.basename(file.filename)}' uploaded successfully!</h3>
        <p>Stored at: {file_path}</p>
        <p>Note: The visualization map reads its data from Supabase ocean_data.</p>
        <br>
        <a href="/visualize/map?parameter=DIC">
            <button style="padding:10px;background:#4CAF50;color:white;border:none;">
                View Bubble Map (DIC)
            </button>
        </a>
        <br><br>
        <a href="/visualize/map?parameter=SST">
            <button style="padding:10px;background:#2196F3;color:white;border:none;">
                View Bubble Map (SST)
            </button>
        </a>
        """
    )


# ==========================================
# BUBBLE MAP - SUPABASE DATA
# ==========================================
@router.get("/map", response_class=HTMLResponse)
def generate_map(
    parameter: str = Query(..., enum=PARAMETERS)
):

    df = load_ocean_data(parameter)

    if df is None:
        return HTMLResponse(
            "<h3>No ocean data available in Supabase.</h3>",
            status_code=404
        )

    sub_df = df[["LAT", "LON", parameter]].copy()

    if sub_df.empty:
        return HTMLResponse(
            f"<h3>No valid data available for {parameter}.</h3>",
            status_code=404
        )

    vmin, vmax = RANGE_LIMITS.get(
        parameter,
        (sub_df[parameter].min(), sub_df[parameter].max())
    )

    fig = px.scatter_geo(
        sub_df,
        lon="LON",
        lat="LAT",
        color=parameter,
        hover_data={
            "LAT": True,
            "LON": True,
            parameter: True
        },
        color_continuous_scale="Viridis",
        range_color=(vmin, vmax),
        title=f"{parameter} ({UNITS.get(parameter, '')}) Bubble Map",
        projection="natural earth"
    )

    fig.update_geos(
        showcountries=True,
        showcoastlines=True,
        lonaxis_range=[
            sub_df["LON"].min() - 2,
            sub_df["LON"].max() + 2
        ],
        lataxis_range=[
            sub_df["LAT"].min() - 2,
            sub_df["LAT"].max() + 2
        ],
    )

    fig.update_coloraxes(
        colorbar_title=f"{parameter} ({UNITS.get(parameter, '')})"
    )

    return HTMLResponse(
        fig.to_html(full_html=True)
    )
