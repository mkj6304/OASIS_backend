#!/usr/bin/env python3
"""
CMLRE Ocean Data Pipeline Web Interface
Flask-based frontend for file uploads and data visualization
"""
import os
import sys
import json
import pandas as pd
from datetime import datetime
from flask import Flask, render_template, request, jsonify, send_file, flash, redirect, url_for
from werkzeug.utils import secure_filename
import tempfile
import shutil

# Add packages to path
sys.path.append('packages')
from ocean_etl import ingest
from cmlre_api import CMLREDataAPI

app = Flask(__name__)
app.secret_key = 'cmlre_ocean_data_pipeline_2025'
app.config['MAX_CONTENT_LENGTH'] = 100 * 1024 * 1024  # 100MB max file size

# Initialize API
api = CMLREDataAPI()

# Allowed file extensions
ALLOWED_EXTENSIONS = {'.csv', '.jpg', '.jpeg', '.png', '.tif', '.tiff', '.fasta', '.fa', '.zip'}

def allowed_file(filename):
    return '.' in filename and os.path.splitext(filename)[1].lower() in ALLOWED_EXTENSIONS

@app.route('/')
def index():
    """Main dashboard page"""
    try:
        # Get summary statistics
        datasets = api.get_datasets()
        species_data = api.get_species_data()
        ocean_summary = api.get_oceanographic_summary()
        biodiversity = api.get_biodiversity_indices()
        
        stats = {
            'total_datasets': len(datasets),
            'total_species': len(species_data) if species_data else 0,
            'avg_temperature': ocean_summary.get('temperature', {}).get('stats', {}).get('mean', 0),
            'biodiversity_index': biodiversity.get('shannon_diversity', 0) if 'error' not in biodiversity else 0
        }
        
        # Recent datasets (last 5)
        recent_datasets = datasets[-5:] if datasets else []
        
        return render_template('index.html', stats=stats, recent_datasets=recent_datasets)
    except Exception as e:
        return render_template('index.html', stats={}, recent_datasets=[], error=str(e))

@app.route('/upload')
def upload_page():
    """File upload page"""
    return render_template('upload.html')

@app.route('/upload', methods=['POST'])
def upload_file():
    """Handle file upload and processing"""
    if 'file' not in request.files:
        flash('No file selected', 'error')
        return redirect(request.url)
    
    file = request.files['file']
    description = request.form.get('description', '')
    
    if file.filename == '':
        flash('No file selected', 'error')
        return redirect(request.url)
    
    if file and allowed_file(file.filename):
        try:
            # Save uploaded file temporarily
            filename = secure_filename(file.filename)
            temp_dir = tempfile.mkdtemp()
            temp_path = os.path.join(temp_dir, filename)
            file.save(temp_path)
            
            # Process through pipeline
            success = process_uploaded_file(temp_path, description)
            
            # Cleanup
            shutil.rmtree(temp_dir)
            
            if success:
                flash(f'File "{filename}" uploaded and processed successfully!', 'success')
                return redirect(url_for('datasets'))
            else:
                flash(f'Error processing file "{filename}"', 'error')
                return redirect(request.url)
                
        except Exception as e:
            flash(f'Upload failed: {str(e)}', 'error')
            return redirect(request.url)
    else:
        flash('Invalid file type. Supported: CSV, Images (JPG, PNG, TIFF), FASTA, ZIP', 'error')
        return redirect(request.url)

def process_uploaded_file(file_path, description):
    """Process uploaded file through the pipeline"""
    try:
        # Step 1: Accept input
        record = ingest.accept_input(file_path)
        
        # Step 2: Validate format
        ok, errs = ingest.validate_file_format(record["staging_path"])
        if not ok:
            return False
        
        # Step 3: Classify dataset
        classification = ingest.classify_dataset(record["staging_path"])
        
        # Step 4: Extract raw metadata
        raw_meta = ingest.extract_raw_metadata(record["staging_path"], record)
        
        # Step 5: Perform QC
        qc_result = ingest.perform_qc(record["staging_path"], classification)
        
        # Step 6: Standardize
        std_path, std_meta = ingest.standardize(record["staging_path"], classification)
        
        # Step 7: Enrich metadata
        enriched = ingest.enrich_metadata(raw_meta, classification)
        enriched['description'] = description  # Add user description
        
        # Step 8: Transform to analysis-ready
        artifacts = ingest.transform_analysis_ready(std_path, classification)
        
        # Step 9: Final validation
        ok, errs = ingest.validate_final_structured(artifacts)
        if not ok:
            return False
        
        # Step 10: Store dataset
        storage = ingest.store_dataset(record["staging_path"], std_path, artifacts, enriched)
        
        # Step 11: Index for search
        index = ingest.index_for_search(enriched)
        
        # Step 12: Trigger downstream
        triggers = ingest.trigger_downstream(classification, storage)
        
        # Step 13: Generate reports
        report = ingest.generate_reports(qc_result, enriched, storage)
        
        return True
        
    except Exception as e:
        print(f"Processing error: {e}")
        return False

@app.route('/datasets')
def datasets():
    """View all datasets"""
    try:
        datasets = api.get_datasets()
        return render_template('datasets.html', datasets=datasets)
    except Exception as e:
        return render_template('datasets.html', datasets=[], error=str(e))

@app.route('/dataset/<dataset_id>')
def view_dataset(dataset_id):
    """View specific dataset details"""
    try:
        dataset_data = api.get_dataset_data(dataset_id)
        
        if 'error' in dataset_data:
            flash(f"Dataset not found: {dataset_data['error']}", 'error')
            return redirect(url_for('datasets'))
        
        # Get QC report
        qc_report = None
        qc_file = f"/data/curated/{dataset_data['file_name']}.qc.json"
        if os.path.exists(qc_file):
            with open(qc_file, 'r') as f:
                qc_report = json.load(f)
        
        return render_template('dataset_detail.html', 
                             dataset=dataset_data, 
                             qc_report=qc_report)
    except Exception as e:
        flash(f"Error loading dataset: {str(e)}", 'error')
        return redirect(url_for('datasets'))

@app.route('/species')
def species():
    """View species data"""
    try:
        species_data = api.get_species_data()
        biodiversity = api.get_biodiversity_indices()
        
        return render_template('species.html', 
                             species_data=species_data, 
                             biodiversity=biodiversity)
    except Exception as e:
        return render_template('species.html', 
                             species_data={}, 
                             biodiversity={}, 
                             error=str(e))

@app.route('/oceanographic')
def oceanographic():
    """View oceanographic data"""
    try:
        ocean_summary = api.get_oceanographic_summary()
        return render_template('oceanographic.html', ocean_summary=ocean_summary)
    except Exception as e:
        return render_template('oceanographic.html', ocean_summary={}, error=str(e))

@app.route('/analytics')
def analytics():
    """Advanced analytics dashboard"""
    try:
        datasets = api.get_datasets()
        species_data = api.get_species_data()
        ocean_summary = api.get_oceanographic_summary()
        biodiversity = api.get_biodiversity_indices()
        
        # Generate analytics data for charts
        analytics_data = {
            'dataset_types': get_dataset_type_distribution(datasets),
            'species_abundance': get_species_abundance_data(species_data),
            'ocean_parameters': get_ocean_parameter_trends(ocean_summary),
            'biodiversity_metrics': biodiversity
        }
        
        return render_template('analytics.html', analytics=analytics_data)
    except Exception as e:
        return render_template('analytics.html', analytics={}, error=str(e))

def get_dataset_type_distribution(datasets):
    """Get distribution of dataset types for charts"""
    type_counts = {}
    for dataset in datasets:
        filename = dataset['file_name']
        if 'oceanographic' in filename.lower():
            data_type = 'Oceanographic'
        elif 'biodiversity' in filename.lower() or 'fish' in filename.lower():
            data_type = 'Biodiversity'
        elif 'edna' in filename.lower():
            data_type = 'eDNA'
        elif any(ext in filename.lower() for ext in ['.jpg', '.png', '.tif']):
            data_type = 'Images'
        else:
            data_type = 'Other'
        
        type_counts[data_type] = type_counts.get(data_type, 0) + 1
    
    return type_counts

def get_species_abundance_data(species_data):
    """Get species abundance data for charts"""
    if not species_data:
        return {}
    
    # Get top 10 species by occurrence
    sorted_species = sorted(species_data.items(), 
                          key=lambda x: x[1]['occurrences'], 
                          reverse=True)[:10]
    
    return {species: data['occurrences'] for species, data in sorted_species}

def get_ocean_parameter_trends(ocean_summary):
    """Get ocean parameter data for charts"""
    trends = {}
    for param, data in ocean_summary.items():
        if data.get('stats'):
            trends[param] = {
                'mean': data['stats']['mean'],
                'min': data['stats']['min'],
                'max': data['stats']['max'],
                'std': data['stats']['std']
            }
    return trends

@app.route('/api/datasets')
def api_datasets():
    """API endpoint for datasets"""
    try:
        datasets = api.get_datasets()
        return jsonify(datasets)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/species')
def api_species():
    """API endpoint for species data"""
    try:
        species_data = api.get_species_data()
        return jsonify(species_data)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/oceanographic')
def api_oceanographic():
    """API endpoint for oceanographic data"""
    try:
        ocean_summary = api.get_oceanographic_summary()
        return jsonify(ocean_summary)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/download/<dataset_id>')
def download_dataset(dataset_id):
    """Download processed dataset"""
    try:
        dataset_data = api.get_dataset_data(dataset_id, format='csv')
        
        if 'error' in dataset_data:
            flash(f"Dataset not found: {dataset_data['error']}", 'error')
            return redirect(url_for('datasets'))
        
        # Create temporary CSV file
        temp_file = tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False)
        temp_file.write(dataset_data['csv_data'])
        temp_file.close()
        
        return send_file(temp_file.name, 
                        as_attachment=True, 
                        download_name=f"dataset_{dataset_id[:8]}.csv",
                        mimetype='text/csv')
    except Exception as e:
        flash(f"Download failed: {str(e)}", 'error')
        return redirect(url_for('datasets'))

if __name__ == '__main__':
    # Ensure data directories exist
    os.makedirs('/data/raw', exist_ok=True)
    os.makedirs('/data/curated', exist_ok=True)
    os.makedirs('/tmp/etl_staging', exist_ok=True)
    
    app.run(debug=True, host='0.0.0.0', port=5000)