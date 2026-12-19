
from fastapi import APIRouter, File, UploadFile, HTTPException
import shutil
import uuid
import os

router = APIRouter()

BASE_DIR = os.path.dirname(__file__)
UPLOAD_DIR = os.path.join(BASE_DIR, "temp_otolith_inputs")
os.makedirs(UPLOAD_DIR, exist_ok=True)


@router.post("/otolith/predict")
async def predict_otolith(file: UploadFile = File(...)):

    if not file.filename.lower().endswith((".png", ".jpg", ".jpeg")):
        raise HTTPException(
            status_code=400,
            detail="File must be an image"
        )

    saved_path = os.path.join(UPLOAD_DIR, f"{uuid.uuid4()}.jpg")

    try:
        with open(saved_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

        # Load the ML module only when inference is requested
        from app.models.inference_retrieval import inference_retrieval

        result = inference_retrieval(saved_path)

        return {"prediction": result}

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

    finally:
        if os.path.exists(saved_path):
            os.remove(saved_path)
