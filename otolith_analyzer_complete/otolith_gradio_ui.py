"""
Otolith Image Analyzer - Gradio Web Interface
User-friendly interface for otolith species identification
"""

import gradio as gr
import torch
from PIL import Image
import json
import pandas as pd
from typing import Dict, Tuple
import sys

sys.path.append('/home/claude')
from otolith_api import OtolithInference


class OtolithAnalyzerUI:
    """Gradio interface for otolith analysis"""
    
    def __init__(self,
                 model_path: str,
                 label_mapping_path: str,
                 db_path: str):
        
        # Initialize inference engine
        self.inference = OtolithInference(
            model_path=model_path,
            label_mapping_path=label_mapping_path,
            db_path=db_path,
            device="cuda"
        )
        
        print("✓ UI initialized successfully")
    
    def analyze_image(self,
                     image: Image.Image,
                     top_k: int,
                     confidence_threshold: float,
                     include_edna: bool,
                     include_morphology: bool) -> Tuple[str, str, str, str, str]:
        """
        Analyze otolith image and format results for display
        
        Returns:
            Tuple of (predictions_html, taxonomy_html, life_history_html, 
                     edna_html, morphology_html)
        """
        
        if image is None:
            return ("Please upload an image", "", "", "", "")
        
        try:
            # Perform analysis
            result = self.inference.analyze_image(
                image=image,
                include_edna=include_edna,
                include_morphology=include_morphology,
                confidence_threshold=confidence_threshold / 100.0,  # Convert percentage to decimal
                top_k=top_k
            )
            
            # Format results
            predictions_html = self._format_predictions(result)
            taxonomy_html = self._format_taxonomy(result)
            life_history_html = self._format_life_history(result)
            edna_html = self._format_edna(result) if include_edna else ""
            morphology_html = self._format_morphology(result) if include_morphology else ""
            
            return (predictions_html, taxonomy_html, life_history_html, 
                   edna_html, morphology_html)
        
        except Exception as e:
            error_msg = f"<div style='color: red;'>Error: {str(e)}</div>"
            return (error_msg, "", "", "", "")
    
    def _format_predictions(self, result: Dict) -> str:
        """Format prediction results as HTML"""
        
        if result['status'] == 'low_confidence':
            html = f"""
            <div style='background-color: #fff3cd; padding: 15px; border-radius: 5px; border-left: 4px solid #ffc107;'>
                <h3>⚠️ Low Confidence Prediction</h3>
                <p>{result['message']}</p>
            </div>
            """
        else:
            pred = result['prediction']
            
            html = f"""
            <div style='background-color: #d4edda; padding: 15px; border-radius: 5px; border-left: 4px solid #28a745;'>
                <h2>🐟 Species Identification</h2>
                <h3 style='margin-top: 10px;'><i>{pred['scientific_name']}</i></h3>
                <div style='font-size: 18px; margin: 10px 0;'>
                    <strong>Confidence:</strong> 
                    <span style='color: #28a745; font-weight: bold;'>{pred['confidence']:.1%}</span>
                </div>
            </div>
            
            <div style='margin-top: 20px;'>
                <h3>Top {len(pred['top_5_predictions'])} Predictions:</h3>
                <table style='width: 100%; border-collapse: collapse; margin-top: 10px;'>
                    <tr style='background-color: #f8f9fa;'>
                        <th style='padding: 10px; text-align: left; border-bottom: 2px solid #dee2e6;'>Rank</th>
                        <th style='padding: 10px; text-align: left; border-bottom: 2px solid #dee2e6;'>Species</th>
                        <th style='padding: 10px; text-align: left; border-bottom: 2px solid #dee2e6;'>Confidence</th>
                    </tr>
            """
            
            for i, p in enumerate(pred['top_5_predictions'], 1):
                color = '#28a745' if i == 1 else '#6c757d'
                html += f"""
                    <tr>
                        <td style='padding: 10px; border-bottom: 1px solid #dee2e6;'>{i}</td>
                        <td style='padding: 10px; border-bottom: 1px solid #dee2e6;'><i>{p['scientific_name']}</i></td>
                        <td style='padding: 10px; border-bottom: 1px solid #dee2e6;'>
                            <div style='background: linear-gradient(to right, {color} {p['confidence']*100}%, #e9ecef {p['confidence']*100}%); 
                                        padding: 5px; border-radius: 3px; text-align: center; color: white;'>
                                {p['confidence']:.1%}
                            </div>
                        </td>
                    </tr>
                """
            
            html += """
                </table>
            </div>
            """
        
        return html
    
    def _format_taxonomy(self, result: Dict) -> str:
        """Format taxonomic information as HTML"""
        
        if 'taxonomy' not in result or not result['taxonomy']:
            return "<p>No taxonomic information available</p>"
        
        tax = result['taxonomy']
        
        html = """
        <div style='background-color: #e7f3ff; padding: 15px; border-radius: 5px; border-left: 4px solid #007bff;'>
            <h3>🔬 Taxonomic Classification</h3>
            <table style='width: 100%; margin-top: 10px;'>
        """
        
        levels = [
            ('Kingdom', tax.get('kingdom')),
            ('Phylum', tax.get('phylum')),
            ('Class', tax.get('class')),
            ('Order', tax.get('order')),
            ('Family', tax.get('family')),
            ('Genus', tax.get('genus')),
            ('Species', tax.get('species'))
        ]
        
        for level, value in levels:
            if value:
                html += f"""
                <tr>
                    <td style='padding: 8px; font-weight: bold; width: 30%;'>{level}:</td>
                    <td style='padding: 8px;'>{value}</td>
                </tr>
                """
        
        if tax.get('authority'):
            html += f"""
            <tr>
                <td style='padding: 8px; font-weight: bold;'>Authority:</td>
                <td style='padding: 8px;'>{tax['authority']}</td>
            </tr>
            """
        
        html += """
            </table>
        </div>
        """
        
        return html
    
    def _format_life_history(self, result: Dict) -> str:
        """Format life history information as HTML"""
        
        if 'life_history' not in result or not result['life_history']:
            return "<p>No life history information available</p>"
        
        lh = result['life_history']
        
        html = """
        <div style='background-color: #fff4e6; padding: 15px; border-radius: 5px; border-left: 4px solid #ff9800;'>
            <h3>🌊 Life History & Ecology</h3>
            <table style='width: 100%; margin-top: 10px;'>
        """
        
        fields = [
            ('Habitat Type', lh.get('habitat_type')),
            ('Depth Range', lh.get('depth_range')),
            ('Trophic Level', lh.get('trophic_level')),
            ('Life Stage', lh.get('life_stage')),
            ('Distribution', lh.get('distribution')),
            ('Fisheries Importance', lh.get('fisheries_importance')),
            ('IUCN Status', lh.get('iucn_status'))
        ]
        
        for field, value in fields:
            if value:
                html += f"""
                <tr>
                    <td style='padding: 8px; font-weight: bold; width: 40%;'>{field}:</td>
                    <td style='padding: 8px;'>{value}</td>
                </tr>
                """
        
        html += """
            </table>
        </div>
        """
        
        # Add distribution map if available
        if 'distribution' in result and result['distribution']:
            html += """
            <div style='margin-top: 20px; background-color: #f8f9fa; padding: 15px; border-radius: 5px;'>
                <h4>📍 Collection Locations</h4>
            """
            
            for i, loc in enumerate(result['distribution'][:3], 1):
                html += f"""
                <div style='margin: 10px 0; padding: 10px; background: white; border-radius: 3px;'>
                    <strong>Location {i}:</strong> {loc.get('locality', 'Unknown')}<br>
                    <strong>Water Body:</strong> {loc.get('water_body', 'Unknown')}<br>
                """
                
                if loc.get('coordinates'):
                    coords = loc['coordinates']
                    html += f"<strong>Coordinates:</strong> {coords['lat']:.4f}°N, {coords['lon']:.4f}°E<br>"
                
                if loc.get('collection_depth_m'):
                    html += f"<strong>Depth:</strong> {loc['collection_depth_m']} m<br>"
                
                html += "</div>"
            
            html += "</div>"
        
        return html
    
    def _format_edna(self, result: Dict) -> str:
        """Format eDNA information as HTML"""
        
        if 'edna' not in result:
            return ""
        
        edna = result['edna']
        
        if not edna['sequences_available']:
            return "<p>No eDNA sequences available for this species</p>"
        
        html = f"""
        <div style='background-color: #e8f5e9; padding: 15px; border-radius: 5px; border-left: 4px solid #4caf50;'>
            <h3>🧬 eDNA Sequences</h3>
            <p><strong>Available Sequences:</strong> {edna['sequence_count']}</p>
        """
        
        for i, seq in enumerate(edna['sequences'][:3], 1):
            html += f"""
            <div style='margin: 15px 0; padding: 10px; background: white; border-radius: 3px; font-family: monospace;'>
                <strong>Sequence {i}:</strong><br>
                <small>{seq.get('header', 'Unknown')}</small><br>
                <div style='margin-top: 5px;'>
                    <strong>Length:</strong> {seq.get('length', 0)} bp &nbsp;|&nbsp; 
                    <strong>GC Content:</strong> {seq.get('gc_content', 0):.2%}
                </div>
                <div style='background: #f5f5f5; padding: 10px; margin-top: 10px; overflow-x: auto; font-size: 12px;'>
                    {seq.get('sequence', 'N/A')}
                </div>
            </div>
            """
        
        html += "</div>"
        
        return html
    
    def _format_morphology(self, result: Dict) -> str:
        """Format morphology information as HTML"""
        
        if 'morphology' not in result or not result['morphology']:
            return "<p>No morphological data available</p>"
        
        morph = result['morphology']
        
        html = """
        <div style='background-color: #f3e5f5; padding: 15px; border-radius: 5px; border-left: 4px solid #9c27b0;'>
            <h3>📏 Morphological Characteristics</h3>
            <table style='width: 100%; margin-top: 10px;'>
        """
        
        fields = [
            ('Maximum Length', f"{morph.get('max_length_cm')} cm" if morph.get('max_length_cm') else None),
            ('Weight', f"{morph.get('weight_kg')} kg" if morph.get('weight_kg') else None),
            ('Body Shape', morph.get('body_shape')),
            ('Otolith Characteristics', morph.get('otolith_characteristics'))
        ]
        
        for field, value in fields:
            if value:
                html += f"""
                <tr>
                    <td style='padding: 8px; font-weight: bold; width: 40%;'>{field}:</td>
                    <td style='padding: 8px;'>{value}</td>
                </tr>
                """
        
        html += """
            </table>
        </div>
        """
        
        # Add otolith images if available
        if 'otolith_images' in result and result['otolith_images']:
            html += """
            <div style='margin-top: 20px; background-color: #f8f9fa; padding: 15px; border-radius: 5px;'>
                <h4>🔍 Reference Otolith Images</h4>
            """
            
            for img in result['otolith_images'][:3]:
                if img.get('image_url'):
                    html += f"""
                    <div style='margin: 10px 0;'>
                        <strong>ID:</strong> {img.get('otolith_id', 'Unknown')}<br>
                        <a href='{img['image_url']}' target='_blank'>View Image</a> | 
                        <a href='{img.get('detail_url', '#')}' target='_blank'>View Details</a>
                    </div>
                    """
            
            html += "</div>"
        
        return html
    
    def create_interface(self) -> gr.Blocks:
        """Create Gradio interface"""
        
        with gr.Blocks(
            title="Otolith Image Analyzer",
            theme=gr.themes.Soft()
        ) as demo:
            
            gr.Markdown("""
            # 🐟 Otolith Image Analyzer
            
            AI-powered species identification from otolith (ear stone) images with comprehensive marine biodiversity data integration.
            
            **Upload an otolith image to get:**
            - Species identification with confidence scores
            - Complete taxonomic classification
            - Life history and ecological information
            - eDNA sequences (when available)
            - Morphological characteristics
            """)
            
            with gr.Row():
                with gr.Column(scale=1):
                    # Input section
                    gr.Markdown("### 📤 Upload Otolith Image")
                    image_input = gr.Image(
                        type="pil",
                        label="Otolith Image",
                        height=400
                    )
                    
                    gr.Markdown("### ⚙️ Analysis Settings")
                    
                    top_k = gr.Slider(
                        minimum=1,
                        maximum=10,
                        value=5,
                        step=1,
                        label="Top K Predictions"
                    )
                    
                    confidence_threshold = gr.Slider(
                        minimum=0,
                        maximum=100,
                        value=0,
                        step=5,
                        label="Confidence Threshold (%)"
                    )
                    
                    include_edna = gr.Checkbox(
                        value=True,
                        label="Include eDNA Sequences"
                    )
                    
                    include_morphology = gr.Checkbox(
                        value=True,
                        label="Include Morphology Data"
                    )
                    
                    analyze_btn = gr.Button(
                        "🔍 Analyze Otolith",
                        variant="primary",
                        size="lg"
                    )
                
                with gr.Column(scale=2):
                    # Output section
                    gr.Markdown("### 📊 Analysis Results")
                    
                    with gr.Tab("🎯 Predictions"):
                        predictions_output = gr.HTML()
                    
                    with gr.Tab("🔬 Taxonomy"):
                        taxonomy_output = gr.HTML()
                    
                    with gr.Tab("🌊 Life History"):
                        life_history_output = gr.HTML()
                    
                    with gr.Tab("🧬 eDNA"):
                        edna_output = gr.HTML()
                    
                    with gr.Tab("📏 Morphology"):
                        morphology_output = gr.HTML()
            
            # Examples section
            gr.Markdown("### 📋 Example Otolith Images")
            gr.Examples(
                examples=[
                    ["/home/claude/otolith_data/Otolith_Images/00001.jpg"],
                    ["/home/claude/otolith_data/Otolith_Images/00002.jpg"],
                    ["/home/claude/otolith_data/Otolith_Images/00003.jpg"],
                ],
                inputs=image_input
            )
            
            # Connect interface
            analyze_btn.click(
                fn=self.analyze_image,
                inputs=[
                    image_input,
                    top_k,
                    confidence_threshold,
                    include_edna,
                    include_morphology
                ],
                outputs=[
                    predictions_output,
                    taxonomy_output,
                    life_history_output,
                    edna_output,
                    morphology_output
                ]
            )
            
            # Footer
            gr.Markdown("""
            ---
            **Note:** This system uses deep learning to identify fish species from otolith images. 
            Results should be verified by taxonomic experts for scientific use.
            
            📚 **Data Sources:** IndOBIS, WORMS Taxonomy, eDNA Database
            """)
        
        return demo


def main():
    """Launch Gradio interface"""
    
    model_path = "/home/claude/otolith_model_output/best_model.pth"
    label_mapping_path = "/home/claude/otolith_model_output/label_mapping.json"
    db_path = "/home/claude/otolith_integrated.db"
    
    print("="*70)
    print("Otolith Image Analyzer - Web Interface")
    print("="*70)
    print()
    
    # Initialize UI
    ui = OtolithAnalyzerUI(
        model_path=model_path,
        label_mapping_path=label_mapping_path,
        db_path=db_path
    )
    
    # Create and launch interface
    demo = ui.create_interface()
    
    print("\n✓ Launching web interface...")
    print("Access the interface at: http://localhost:7860")
    print()
    
    demo.launch(
        server_name="0.0.0.0",
        server_port=7860,
        share=False
    )


if __name__ == "__main__":
    main()
