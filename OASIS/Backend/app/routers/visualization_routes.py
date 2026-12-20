from fastapi import APIRouter, UploadFile, File, Query
from fastapi.responses import HTMLResponse
import pandas as pd
import plotly.express as px
import os

router = APIRouter(prefix="/visualize", tags=["Visualization"])


# ===============================
# Local upload storage directory
# ===============================
BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(__file__)))
UPLOAD_DIR = os.path.join(BASE_DIR, "uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)

print("USING UPLOAD_DIR:", UPLOAD_DIR)


# ===============================
# Load latest ocean file
# ===============================

def load_ocean_data():
    required_columns = {"LAT", "LON"}

    files = [
        os.path.join(UPLOAD_DIR, f)
        for f in os.listdir(UPLOAD_DIR)
        if f.lower().endswith(".csv")
    ]

    # Check newest files first, but only accept valid ocean datasets.
    files.sort(key=os.path.getmtime, reverse=True)

    for full_path in files:
        try:
            df = pd.read_csv(full_path)

            if required_columns.issubset(df.columns) and any(
                col in df.columns for col in PARAMETERS
            ):
                print("LOADING VALID OCEAN FILE:", full_path)
                return df

            print("SKIPPING INVALID OCEAN FILE:", full_path)
            print("AVAILABLE COLUMNS:", df.columns.tolist())

        except Exception as e:
            print("ERROR READING FILE:", full_path, e)

    print("NO VALID OCEAN DATASET FOUND.")
    return None



# ===================================
# NEW: Upload ocean dataset endpoint
# ===================================
@router.post("/upload")
async def upload_ocean_dataset(file: UploadFile = File(...)):
    if not file.filename.endswith(".csv"):
        return {"status": "error", "detail": "Upload CSV only"}

    # save file locally
    file_path = os.path.join(UPLOAD_DIR, file.filename)
    with open(file_path, "wb") as buffer:
        buffer.write(await file.read())

    return HTMLResponse(
        f"""
        <h3>File '{file.filename}' uploaded successfully!</h3>
        <p>Stored at: {file_path}</p>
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


# ============================
# PARAMETERS & UNITS
# ============================
PARAMETERS = ["DIC", "MLD", "PCO2_ORIGINAL", "CHL", "NO3", "SSS", "SST", "DEVIANT_UNCERTAINTY"]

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


# ==========================================
# BUBBLE MAP (NO CHANGE - SAME AS BEFORE)
# ==========================================
@router.get("/map", response_class=HTMLResponse)
def generate_map(parameter: str = Query(..., enum=PARAMETERS)):

    df = load_ocean_data()
    if df is None:
        return HTMLResponse("<h3>No ocean data uploaded yet</h3>")

    sub_df = df[["LAT", "LON", parameter]].copy().dropna()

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

    vmin, vmax = RANGE_LIMITS.get(parameter, (sub_df[parameter].min(), sub_df[parameter].max()))

    fig = px.scatter_geo(
        sub_df,
        lon="LON",
        lat="LAT",
        color=parameter,
        hover_data={"LAT": True, "LON": True, parameter: True},
        color_continuous_scale="Viridis",
        range_color=(vmin, vmax),
        title=f"{parameter} ({UNITS.get(parameter, '')}) Bubble Map",
        projection="natural earth"
    )

    fig.update_geos(
        showcountries=True,
        showcoastlines=True,
        lonaxis_range=[df["LON"].min() - 2, df["LON"].max() + 2],
        lataxis_range=[df["LAT"].min() - 2, df["LAT"].max() + 2],
    )

    fig.update_coloraxes(colorbar_title=f"{parameter} ({UNITS.get(parameter, '')})")
    return HTMLResponse(fig.to_html(full_html=True))
