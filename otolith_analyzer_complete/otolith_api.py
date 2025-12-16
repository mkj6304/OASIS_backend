"""
Otolith Image Analyzer - Inference & API Module
FastAPI-based REST API for otolith species identification
"""

import torch
import torch.nn.functional as F
from PIL import Image
import numpy as np
import json
import sqlite3
from pathlib import Path
from typing import Dict, List, Optional, Tuple
import io
import base64

from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel
import uvicorn

# Import custom modules
import sys
sys.path.append('/home/claude')
from otolith_model_training import OtolithClassifier, DataAugmentation

# add near top of file (where app is created)
from fastapi.middleware.cors import CORSMiddleware

# Allowed origins — include your frontend(s)
origins = [
    "http://localhost:3000",
    "http://127.0.0.1:3000",
    # add any other dev hosts or production origins here, e.g.
    # "https://your-production-domain.com",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,          # or ["*"] to allow all origins (dev only)
    allow_credentials=True,
    allow_methods=["*"],            # allow GET, POST, OPTIONS, etc.
    allow_headers=["*"],            # allow custom headers
)



class OtolithInference:
    """Handles model inference for otolith images"""
    
    def __init__(self,
                 model_path: str,
                 label_mapping_path: str,
                 db_path: str,
                 device: str = "cuda"):
        
        self.device = torch.device(device if torch.cuda.is_available() else "cpu")
        
        # Load label mapping
        with open(label_mapping_path, 'r') as f:
            mapping = json.load(f)
            self.label_to_idx = mapping['label_to_idx']
            self.idx_to_label = {int(k): v for k, v in mapping['idx_to_label'].items()}
        
        # Load model
        checkpoint = torch.load(model_path, map_location=self.device)
        num_classes = checkpoint['num_classes']
        
        self.model = OtolithClassifier(
            model_type="efficientnet_b4",
            num_classes=num_classes,
            pretrained=False
        ).to(self.device)
        
        self.model.load_state_dict(checkpoint['model_state_dict'])
        self.model.eval()
        
        # Load database
        self.db_path = db_path
        
        # Image transforms
        self.transform = DataAugmentation.get_val_transforms(img_size=384)
        
        print(f"✓ Model loaded on {self.device}")
        print(f"✓ Number of classes: {num_classes}")
    
    def preprocess_image(self, image: Image.Image) -> torch.Tensor:
        """Preprocess image for inference"""
        
        # Convert to RGB
        if image.mode != 'RGB':
            image = image.convert('RGB')
        
        # Convert to numpy array
        image_np = np.array(image)
        
        # Apply transforms
        augmented = self.transform(image=image_np)
        image_tensor = augmented['image']
        
        # Add batch dimension
        image_tensor = image_tensor.unsqueeze(0)
        
        return image_tensor
    
    def predict(self, 
                image: Image.Image,
                top_k: int = 5) -> Tuple[List[Dict], torch.Tensor]:
        """
        Predict species from otolith image
        
        Returns:
            predictions: List of top-k predictions with confidence scores
            features: Extracted feature vector
        """
        
        # Preprocess
        image_tensor = self.preprocess_image(image).to(self.device)
        
        # Forward pass
        with torch.no_grad():
            # Get features
            features = self.model.extract_features(image_tensor)
            
            # Get predictions
            outputs = self.model(image_tensor)
            probabilities = F.softmax(outputs, dim=1)
        
        # Get top-k predictions
        top_probs, top_indices = torch.topk(probabilities, min(top_k, probabilities.size(1)))
        
        predictions = []
        for prob, idx in zip(top_probs[0], top_indices[0]):
            predictions.append({
                'species_id': int(idx),
                'scientific_name': self.idx_to_label[int(idx)],
                'confidence': float(prob)
            })
        
        return predictions, features
    
    def get_comprehensive_info(self, scientific_name: str) -> Dict:
        """Get comprehensive species information from database"""
        
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Get species ID
        cursor.execute("SELECT species_id FROM species WHERE scientific_name = ?",
                      (scientific_name,))
        result = cursor.fetchone()
        
        if not result:
            conn.close()
            return {"error": "Species not found in database"}
        
        species_id = result[0]
        
        # Get all information
        info = {
            'species_identification': self._get_species_basic(cursor, species_id),
            'taxonomy': self._get_taxonomy(cursor, species_id),
            'edna_sequences': self._get_edna_sequences(cursor, species_id),
            'morphology': self._get_morphology(cursor, species_id),
            'life_history': self._get_life_history(cursor, species_id),
            'environmental': self._get_environmental_data(cursor, species_id),
            'collection_events': self._get_collection_events(cursor, species_id),
            'otolith_images': self._get_otolith_images(cursor, species_id)
        }
        
        conn.close()
        return info
    
    def _get_species_basic(self, cursor, species_id: int) -> Dict:
        cursor.execute("""
        SELECT scientific_name, common_name, otolith_id, family, genus, species
        FROM species WHERE species_id = ?
        """, (species_id,))
        row = cursor.fetchone()
        if row:
            return {
                'scientific_name': row[0],
                'common_name': row[1],
                'otolith_id': row[2],
                'family': row[3],
                'genus': row[4],
                'species': row[5]
            }
        return {}
    
    def _get_taxonomy(self, cursor, species_id: int) -> Dict:
        cursor.execute("""
        SELECT kingdom, phylum, class, order_name, family, genus, species, authority
        FROM taxonomy WHERE species_id = ?
        """, (species_id,))
        row = cursor.fetchone()
        if row:
            return {
                'kingdom': row[0],
                'phylum': row[1],
                'class': row[2],
                'order': row[3],
                'family': row[4],
                'genus': row[5],
                'species': row[6],
                'authority': row[7]
            }
        return {}
    
    def _get_edna_sequences(self, cursor, species_id: int) -> List[Dict]:
        cursor.execute("""
        SELECT sequence_header, sequence, sequence_length, gc_content
        FROM edna_sequences WHERE species_id = ? LIMIT 5
        """, (species_id,))
        sequences = []
        for row in cursor.fetchall():
            sequences.append({
                'header': row[0],
                'sequence': row[1][:100] + "..." if len(row[1]) > 100 else row[1],
                'length': row[2],
                'gc_content': round(row[3], 4) if row[3] else None
            })
        return sequences
    
    def _get_morphology(self, cursor, species_id: int) -> Dict:
        cursor.execute("""
        SELECT max_length_cm, weight_kg, body_shape, otolith_characteristics
        FROM morphology WHERE species_id = ?
        """, (species_id,))
        row = cursor.fetchone()
        if row:
            return {
                'max_length_cm': row[0],
                'weight_kg': row[1],
                'body_shape': row[2],
                'otolith_characteristics': row[3]
            }
        return {}
    
    def _get_life_history(self, cursor, species_id: int) -> Dict:
        cursor.execute("""
        SELECT habitat_type, depth_min_m, depth_max_m, trophic_level,
               life_stage, distribution, fisheries_importance, iucn_status
        FROM life_history WHERE species_id = ?
        """, (species_id,))
        row = cursor.fetchone()
        if row:
            return {
                'habitat_type': row[0],
                'depth_range': f"{row[1]}-{row[2]}m" if row[1] and row[2] else None,
                'trophic_level': row[3],
                'life_stage': row[4],
                'distribution': row[5],
                'fisheries_importance': row[6],
                'iucn_status': row[7]
            }
        return {}
    
    def _get_environmental_data(self, cursor, species_id: int) -> List[Dict]:
        cursor.execute("""
        SELECT water_body, locality, latitude, longitude, collection_depth_m
        FROM environmental_data WHERE species_id = ? LIMIT 3
        """, (species_id,))
        data = []
        for row in cursor.fetchall():
            data.append({
                'water_body': row[0],
                'locality': row[1],
                'coordinates': {'lat': row[2], 'lon': row[3]} if row[2] and row[3] else None,
                'collection_depth_m': row[4]
            })
        return data
    
    def _get_collection_events(self, cursor, species_id: int) -> List[Dict]:
        cursor.execute("""
        SELECT project_code, platform, collection_method, collection_date
        FROM collection_events WHERE species_id = ? LIMIT 3
        """, (species_id,))
        events = []
        for row in cursor.fetchall():
            events.append({
                'project_code': row[0],
                'platform': row[1],
                'collection_method': row[2],
                'collection_date': row[3]
            })
        return events
    
    def _get_otolith_images(self, cursor, species_id: int) -> List[Dict]:
        cursor.execute("""
        SELECT otolith_id, image_url, detail_url
        FROM otolith_images WHERE species_id = ?
        """, (species_id,))
        images = []
        for row in cursor.fetchall():
            images.append({
                'otolith_id': row[0],
                'image_url': row[1],
                'detail_url': row[2]
            })
        return images
    
    def analyze_image(self,
                     image: Image.Image,
                     include_edna: bool = True,
                     include_morphology: bool = True,
                     confidence_threshold: float = 0.0,
                     top_k: int = 5) -> Dict:
        """
        Complete analysis pipeline
        
        Args:
            image: PIL Image of otolith
            include_edna: Include eDNA sequences in response
            include_morphology: Include morphology data in response
            confidence_threshold: Minimum confidence for valid prediction
            top_k: Number of top predictions to return
        
        Returns:
            Comprehensive analysis results
        """
        
        # Get predictions
        predictions, features = self.predict(image, top_k=top_k)
        
        # Top prediction
        top_prediction = predictions[0]
        
        # Check confidence threshold
        if top_prediction['confidence'] < confidence_threshold:
            return {
                'status': 'low_confidence',
                'message': f"Prediction confidence ({top_prediction['confidence']:.2%}) below threshold ({confidence_threshold:.2%})",
                'predictions': predictions
            }
        
        # Get comprehensive info for top prediction
        comprehensive_info = self.get_comprehensive_info(top_prediction['scientific_name'])
        
        # Build response
        response = {
            'status': 'success',
            'prediction': {
                'scientific_name': top_prediction['scientific_name'],
                'confidence': top_prediction['confidence'],
                'top_5_predictions': predictions
            },
            'taxonomy': comprehensive_info.get('taxonomy', {}),
            'life_history': comprehensive_info.get('life_history', {}),
            'distribution': comprehensive_info.get('environmental', []),
            'collection_history': comprehensive_info.get('collection_events', []),
            'otolith_images': comprehensive_info.get('otolith_images', [])
        }
        
        # Optional fields
        if include_edna:
            response['edna'] = {
                'sequences_available': len(comprehensive_info.get('edna_sequences', [])) > 0,
                'sequence_count': len(comprehensive_info.get('edna_sequences', [])),
                'sequences': comprehensive_info.get('edna_sequences', [])
            }
        
        if include_morphology:
            response['morphology'] = comprehensive_info.get('morphology', {})
        
        return response


# FastAPI Application
app = FastAPI(
    title="Otolith Image Analyzer API",
    description="AI-powered species identification from otolith images with integrated marine data",
    version="1.0.0"
)

# Global inference engine
inference_engine = None


@app.on_event("startup")
async def startup_event():
    """Initialize inference engine on startup"""
    global inference_engine
    
    model_path = "/home/claude/otolith_model_output/best_model.pth"
    label_mapping_path = "/home/claude/otolith_model_output/label_mapping.json"
    db_path = "/home/claude/otolith_integrated.db"
    
    try:
        inference_engine = OtolithInference(
            model_path=model_path,
            label_mapping_path=label_mapping_path,
            db_path=db_path,
            device="cuda"
        )
        print("✓ API ready for requests")
    except Exception as e:
        print(f"Error initializing inference engine: {e}")
        print("API will not be able to process requests")


class AnalyzeRequest(BaseModel):
    """Request model for image analysis"""
    image_base64: str
    include_edna: bool = True
    include_morphology: bool = True
    confidence_threshold: float = 0.0
    top_k: int = 5


@app.post("/api/v1/analyze")
async def analyze_otolith(request: AnalyzeRequest):
    """
    Analyze otolith image and return comprehensive species information
    
    Request body:
    {
        "image_base64": "base64_encoded_image",
        "include_edna": true,
        "include_morphology": true,
        "confidence_threshold": 0.7,
        "top_k": 5
    }
    """
    
    if inference_engine is None:
        raise HTTPException(status_code=500, detail="Inference engine not initialized")
    
    try:
        # Decode base64 image
        image_data = base64.b64decode(request.image_base64)
        image = Image.open(io.BytesIO(image_data))
        
        # Analyze
        result = inference_engine.analyze_image(
            image=image,
            include_edna=request.include_edna,
            include_morphology=request.include_morphology,
            confidence_threshold=request.confidence_threshold,
            top_k=request.top_k
        )
        
        return JSONResponse(content=result)
    
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/api/v1/analyze/upload")
async def analyze_otolith_upload(file: UploadFile = File(...)):
    """
    Analyze uploaded otolith image
    """
    
    if inference_engine is None:
        raise HTTPException(status_code=500, detail="Inference engine not initialized")
    
    try:
        # Read image
        contents = await file.read()
        image = Image.open(io.BytesIO(contents))
        
        # Analyze
        result = inference_engine.analyze_image(
            image=image,
            include_edna=True,
            include_morphology=True,
            confidence_threshold=0.0,
            top_k=5
        )
        
        return JSONResponse(content=result)
    
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.get("/api/v1/species/{scientific_name}")
async def get_species_info(scientific_name: str):
    """Get comprehensive information for a species"""
    
    if inference_engine is None:
        raise HTTPException(status_code=500, detail="Inference engine not initialized")
    
    try:
        info = inference_engine.get_comprehensive_info(scientific_name)
        
        if 'error' in info:
            raise HTTPException(status_code=404, detail=info['error'])
        
        return JSONResponse(content=info)
    
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.get("/api/v1/health")
async def health_check():
    """API health check"""
    return {
        "status": "healthy",
        "model_loaded": inference_engine is not None,
        "device": str(inference_engine.device) if inference_engine else None
    }


@app.get("/")
async def root():
    """API root endpoint"""
    return {
        "name": "Otolith Image Analyzer API",
        "version": "1.0.0",
        "endpoints": {
            "analyze": "POST /api/v1/analyze",
            "analyze_upload": "POST /api/v1/analyze/upload",
            "species_info": "GET /api/v1/species/{scientific_name}",
            "health": "GET /api/v1/health"
        }
    }


def main():
    """Start API server"""
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8003,
        log_level="info"
    )


if __name__ == "__main__":
    main()
