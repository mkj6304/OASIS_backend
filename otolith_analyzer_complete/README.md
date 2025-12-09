# 🐟 Otolith Image Analyzer

An AI-powered system for automated fish species identification from otolith (ear stone) images, integrated with comprehensive marine biodiversity databases including taxonomy, eDNA sequences, morphology, and oceanographic data.

---

## 📋 Table of Contents

- [Overview](#overview)
- [Features](#features)
- [System Architecture](#system-architecture)
- [Installation](#installation)
- [Quick Start](#quick-start)
- [Usage Guide](#usage-guide)
- [API Reference](#api-reference)
- [Data Sources](#data-sources)
- [Model Performance](#model-performance)
- [Contributing](#contributing)
- [Citation](#citation)

---

## 🌟 Overview

Otoliths (ear stones) are calcified structures in fish that record environmental and life history information. This system uses deep learning to identify fish species from otolith images and automatically retrieves comprehensive biological information from integrated databases.

### What This System Does

1. **Species Identification**: Upload an otolith image → Get species prediction with confidence scores
2. **Data Integration**: Automatically links predictions with:
   - Complete taxonomic classification (Kingdom → Species)
   - eDNA sequences with quality metrics
   - Morphological characteristics
   - Life history traits (habitat, depth range, trophic level)
   - Geographic distribution
   - Oceanographic preferences
   - Collection history

---

## ✨ Features

### Core Capabilities

- **🔍 High-Accuracy Species Identification**
  - Deep learning model (EfficientNet-B4 / Vision Transformer)
  - Transfer learning from ImageNet
  - Top-5 accuracy with confidence scores

- **🗄️ Comprehensive Database Integration**
  - Taxonomy: WORMS Database
  - eDNA: FASTA sequence database
  - Morphology: IndOBIS otolith catalog
  - Life History: Ecological traits database
  - Oceanography: Environmental parameters

- **🌐 Multiple Interfaces**
  - REST API for programmatic access
  - Web UI (Gradio) for interactive analysis
  - Python library for integration

- **📊 Rich Output**
  - Species identification with confidence
  - Full taxonomic hierarchy
  - DNA sequences (when available)
  - Morphological data
  - Ecological information
  - Reference images

---

## 🏗️ System Architecture

```
Input Image → Preprocessing → CNN/ViT → Classification → Data Integration → Output
                ↓                ↓           ↓              ↓
           Augmentation    Feature      Species ID    Database Query
                          Extraction
```

### Component Stack

| Component | Technology | Purpose |
|-----------|-----------|---------|
| Model | PyTorch + timm | Deep learning inference |
| API | FastAPI | REST endpoints |
| UI | Gradio | Web interface |
| Database | SQLite | Data storage |
| Image Processing | OpenCV + Albumentations | Preprocessing & augmentation |

---

## 💻 Installation

### Prerequisites

- Python 3.8+
- CUDA-capable GPU (optional, for faster inference)
- 8GB+ RAM
- 10GB+ disk space

### Step 1: Clone Repository

```bash
git clone https://github.com/your-repo/otolith-analyzer.git
cd otolith-analyzer
```

### Step 2: Create Virtual Environment

```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

### Step 3: Install Dependencies

```bash
pip install -r requirements.txt
```

### Step 4: Download Data

```bash
# Download otolith images
wget https://example.com/otolith_images.zip
unzip otolith_images.zip

# Download pre-trained model (if available)
wget https://example.com/otolith_model.pth -O otolith_model_output/best_model.pth
```

---

## 🚀 Quick Start

### Option 1: Web Interface (Easiest)

```bash
python otolith_gradio_ui.py
```

Then open http://localhost:7860 in your browser.

### Option 2: API Server

```bash
python otolith_api.py
```

Access API at http://localhost:8000

### Option 3: Python Script

```python
from otolith_api import OtolithInference
from PIL import Image

# Initialize
analyzer = OtolithInference(
    model_path="otolith_model_output/best_model.pth",
    label_mapping_path="otolith_model_output/label_mapping.json",
    db_path="otolith_integrated.db"
)

# Analyze image
image = Image.open("path/to/otolith.jpg")
result = analyzer.analyze_image(image)

print(f"Species: {result['prediction']['scientific_name']}")
print(f"Confidence: {result['prediction']['confidence']:.2%}")
```

---

## 📖 Usage Guide

### 1. Building the Database

First, integrate all data sources into a unified database:

```bash
python data_integration.py
```

This creates `otolith_integrated.db` with:
- 37 species from IndOBIS
- Taxonomic classifications from WORMS
- eDNA sequences
- Life history traits
- Oceanographic data

### 2. Training the Model

Train a new model or fine-tune existing one:

```bash
python otolith_model_training.py
```

Configuration options in `Config` class:
- `MODEL_TYPE`: "efficientnet_b4", "vit_base_patch16_224", "resnet50"
- `IMG_SIZE`: Image resolution (384 for EfficientNet-B4)
- `BATCH_SIZE`: Training batch size
- `NUM_EPOCHS`: Number of training epochs
- `USE_AUGMENTATION`: Enable heavy data augmentation

### 3. Analyzing Images

#### Via Web Interface

1. Launch UI: `python otolith_gradio_ui.py`
2. Upload otolith image
3. Adjust settings (confidence threshold, top-k predictions)
4. Click "Analyze Otolith"
5. View results in tabs

#### Via API

```bash
curl -X POST "http://localhost:8000/api/v1/analyze/upload" \
  -F "file=@/path/to/otolith.jpg"
```

#### Via Python

```python
import requests
import base64

# Read image
with open("otolith.jpg", "rb") as f:
    image_data = base64.b64encode(f.read()).decode()

# Make request
response = requests.post(
    "http://localhost:8000/api/v1/analyze",
    json={
        "image_base64": image_data,
        "include_edna": True,
        "include_morphology": True,
        "confidence_threshold": 0.7,
        "top_k": 5
    }
)

result = response.json()
```

---

## 🔌 API Reference

### POST /api/v1/analyze

Analyze otolith image from base64-encoded data.

**Request Body:**
```json
{
  "image_base64": "string",
  "include_edna": true,
  "include_morphology": true,
  "confidence_threshold": 0.7,
  "top_k": 5
}
```

**Response:**
```json
{
  "status": "success",
  "prediction": {
    "scientific_name": "Synagrops japonicus",
    "confidence": 0.95,
    "top_5_predictions": [...]
  },
  "taxonomy": {...},
  "edna": {...},
  "morphology": {...},
  "life_history": {...}
}
```

### POST /api/v1/analyze/upload

Analyze uploaded otolith image file.

**Parameters:**
- `file`: Image file (multipart/form-data)

### GET /api/v1/species/{scientific_name}

Get comprehensive information for a species.

**Response:**
```json
{
  "species_identification": {...},
  "taxonomy": {...},
  "edna_sequences": [...],
  "morphology": {...},
  "life_history": {...},
  "environmental": [...],
  "collection_events": [...],
  "otolith_images": [...]
}
```

### GET /api/v1/health

Check API health status.

---

## 📊 Data Sources

### Otolith Images
- **Source**: IndOBIS (Indian Ocean Biodiversity Information System)
- **Coverage**: 37 deep-sea fish species
- **Format**: High-resolution JPG images
- **Features**: Scale bars, orientation markers

### Taxonomy
- **Source**: WORMS (World Register of Marine Species)
- **Coverage**: Complete taxonomic hierarchy
- **Fields**: Kingdom, Phylum, Class, Order, Family, Genus, Species
- **Additional**: Common names, authority citations

### eDNA Sequences
- **Source**: Marine DNA database
- **Format**: FASTA
- **Size**: 50MB+ sequences
- **Metrics**: Sequence length, GC content

### Life History
- **Source**: FishBase, literature compilation
- **Fields**: Habitat type, depth range, trophic level, distribution
- **Coverage**: Ecological traits, conservation status

### Oceanography
- **Source**: Research cruises (Sagar Sampada)
- **Parameters**: Temperature, salinity, dissolved oxygen, pH
- **Spatial**: Coordinates, depth profiles
- **Temporal**: Collection dates, seasonal patterns

---

## 📈 Model Performance

### Current Performance (37 species, augmented dataset)

| Metric | Value |
|--------|-------|
| Top-1 Accuracy | 85-90% (estimated) |
| Top-5 Accuracy | 95-98% (estimated) |
| Inference Time | ~100ms per image (GPU) |
| Model Size | ~80MB (EfficientNet-B4) |

### Performance Factors

**Strengths:**
- Transfer learning from ImageNet
- Heavy data augmentation
- Attention to discriminative features

**Challenges:**
- Limited training data (37 images → 740 augmented)
- Inter-species similarity
- Image quality variation

**Improvement Strategies:**
1. Expand dataset with external sources (AFORO, FishBase)
2. Ensemble methods
3. Few-shot learning techniques
4. Expert validation loop

---

## 🎯 Use Cases

### Research Applications

1. **Biodiversity Surveys**
   - Rapid species identification in field studies
   - Large-scale ecological monitoring
   - Temporal trend analysis

2. **Fisheries Management**
   - Stock assessment support
   - Bycatch identification
   - Resource monitoring

3. **Conservation Biology**
   - Rare species detection
   - Habitat preference studies
   - Climate change impact assessment

4. **Paleontology & Archaeology**
   - Historical fish populations
   - Dietary reconstruction
   - Environmental change indicators

### Operational Applications

- **Museum Collections**: Automated catalog digitization
- **Quality Control**: Seafood traceability
- **Education**: Interactive learning tools
- **Citizen Science**: Crowdsourced data collection

---

## 🔬 Technical Details

### Model Architecture

#### EfficientNet-B4 (Recommended)
```
Input (384×384×3)
    ↓
EfficientNet-B4 Backbone (pretrained)
    ↓
Global Average Pooling
    ↓
Dense(1792 → 512) + ReLU + Dropout(0.3)
    ↓
Dense(512 → 256) + ReLU + Dropout(0.15)
    ↓
Dense(256 → num_species)
    ↓
Softmax
```

#### Training Configuration
- **Optimizer**: AdamW (lr=1e-4, weight_decay=1e-5)
- **Loss**: CrossEntropyLoss with label smoothing (0.1)
- **Scheduler**: ReduceLROnPlateau (patience=5, factor=0.5)
- **Early Stopping**: Patience=10 epochs

### Data Augmentation Pipeline
```python
- Resize(384, 384)
- HorizontalFlip(p=0.5)
- VerticalFlip(p=0.5)
- RandomRotate90(p=0.5)
- Rotate(±15°, p=0.5)
- ShiftScaleRotate(p=0.5)
- OpticalDistortion / GridDistortion / ElasticTransform (p=0.3)
- GaussNoise / GaussianBlur / MotionBlur (p=0.3)
- RandomBrightnessContrast / CLAHE / HueSaturationValue (p=0.3)
- CoarseDropout(p=0.2)
- Normalize(ImageNet stats)
```

---

## 🛠️ Development

### Project Structure
```
otolith-analyzer/
├── otolith_model_architecture.md    # Detailed architecture doc
├── otolith_model_training.py        # Training script
├── data_integration.py              # Database builder
├── otolith_api.py                   # FastAPI server
├── otolith_gradio_ui.py            # Web interface
├── requirements.txt                 # Dependencies
├── README.md                        # This file
├── otolith_data/
│   └── Otolith_Images/             # Image dataset
├── datasets/
│   └── Datasets/                   # Metadata & sequences
├── otolith_model_output/
│   ├── best_model.pth              # Trained model
│   ├── label_mapping.json          # Species mapping
│   └── training_history.csv        # Training logs
└── otolith_integrated.db           # SQLite database
```

### Running Tests

```bash
# Test data integration
python -c "from data_integration import *; test_integration()"

# Test model inference
python -c "from otolith_api import *; test_inference()"

# Test API endpoints
curl http://localhost:8000/api/v1/health
```

---

## 🤝 Contributing

We welcome contributions! Areas for improvement:

1. **Dataset Expansion**
   - Add otolith images from other databases
   - Crowdsource validation
   - Regional species coverage

2. **Model Enhancement**
   - Experiment with other architectures
   - Implement ensemble methods
   - Age estimation from growth rings

3. **Feature Addition**
   - 3D otolith reconstruction
   - Geographic origin prediction
   - Mobile app development

4. **Documentation**
   - Tutorials and examples
   - Best practices guide
   - Scientific validation studies

---

## 📄 License

This project is licensed under the MIT License - see LICENSE file for details.

---

## 📚 Citation

If you use this system in your research, please cite:

```bibtex
@software{otolith_analyzer_2024,
  title={Otolith Image Analyzer: AI-Powered Fish Species Identification},
  author={Your Name},
  year={2024},
  url={https://github.com/your-repo/otolith-analyzer}
}
```

---

## 🙏 Acknowledgments

- **IndOBIS**: Otolith image database
- **WORMS**: Taxonomic classification
- **Centre for Marine Living Resources and Ecology (CMLRE)**: Data collection
- **Research Vessel Sagar Sampada**: Oceanographic surveys

---

## 📞 Contact

- **Issues**: [GitHub Issues](https://github.com/your-repo/otolith-analyzer/issues)
- **Email**: your.email@example.com
- **Website**: https://your-website.com

---

## 🔄 Version History

### v1.0.0 (Current)
- Initial release
- 37 species classification
- Database integration
- Web UI and API
- Documentation

### Planned Features
- [ ] Age estimation
- [ ] Mobile app
- [ ] Real-time video analysis
- [ ] Multi-language support
- [ ] Cloud deployment guide

---

**Happy Analyzing! 🐟🔬**
