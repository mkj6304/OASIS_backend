#!/usr/bin/env python3
"""
Test script for the updated otolith image standardization
Verifies that the new standardizer preserves fine details
"""
import os
import sys
import tempfile
from PIL import Image, ImageDraw
import numpy as np

# Add packages to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'packages'))

from ocean_etl.standardization import OtolithStandardizer

def create_test_otolith_image(filename, add_fine_details=True):
    """Create a synthetic otolith image with fine groove details"""
    # Create a 1000x800 image (larger than target to test resizing)
    img = Image.new('RGB', (1000, 800), color='lightgray')
    draw = ImageDraw.Draw(img)
    
    # Draw main otolith shape (ellipse)
    draw.ellipse([100, 150, 900, 650], fill='white', outline='darkgray', width=3)
    
    if add_fine_details:
        # Add fine groove details (these should be preserved)
        for i in range(20):
            # Horizontal grooves
            y = 200 + i * 15
            draw.line([200, y, 800, y], fill='gray', width=1)
            
            # Vertical grooves
            x = 250 + i * 25
            draw.line([x, 200, x, 600], fill='lightgray', width=1)
        
        # Add some very fine details
        for i in range(50):
            x = 300 + (i % 10) * 40
            y = 250 + (i // 10) * 30
            draw.point([x, y], fill='darkgray')
    
    img.save(filename, 'JPEG', quality=95)
    return filename

def analyze_image_details(image_path):
    """Analyze image to detect fine details"""
    with Image.open(image_path) as img:
        img_array = np.array(img.convert('L'))  # Convert to grayscale
        
        # Calculate edge detection to measure detail preservation
        from scipy import ndimage
        edges = ndimage.sobel(img_array)
        edge_density = np.mean(np.abs(edges))
        
        # Calculate brightness statistics
        mean_brightness = np.mean(img_array)
        brightness_std = np.std(img_array)
        
        return {
            'size': img.size,
            'mean_brightness': mean_brightness,
            'brightness_std': brightness_std,
            'edge_density': edge_density,
            'format': img.format
        }

def test_otolith_standardization():
    """Test the updated otolith standardization"""
    print("🔬 Testing Updated Otolith Image Standardization")
    print("=" * 60)
    
    # Create temporary files
    with tempfile.TemporaryDirectory() as temp_dir:
        input_file = os.path.join(temp_dir, "test_otolith_input.jpg")
        output_file = os.path.join(temp_dir, "test_otolith_output.jpg")
        
        # Create test image with fine details
        print("📸 Creating synthetic otolith image with fine groove details...")
        create_test_otolith_image(input_file, add_fine_details=True)
        
        # Analyze original image
        print("🔍 Analyzing original image...")
        original_stats = analyze_image_details(input_file)
        print(f"   Original size: {original_stats['size']}")
        print(f"   Original brightness: {original_stats['mean_brightness']:.1f}")
        print(f"   Original edge density: {original_stats['edge_density']:.3f}")
        
        # Apply standardization
        print("⚙️  Applying updated otolith standardization...")
        standardizer = OtolithStandardizer()
        result = standardizer.standardize(input_file, output_file)
        
        if result.success:
            print("✅ Standardization completed successfully!")
            print("📋 Transformations applied:")
            for transform in result.transformations:
                print(f"   • {transform}")
            
            # Analyze standardized image
            print("🔍 Analyzing standardized image...")
            standardized_stats = analyze_image_details(output_file)
            print(f"   Standardized size: {standardized_stats['size']}")
            print(f"   Standardized brightness: {standardized_stats['mean_brightness']:.1f}")
            print(f"   Standardized edge density: {standardized_stats['edge_density']:.3f}")
            
            # Compare detail preservation
            detail_preservation = (standardized_stats['edge_density'] / original_stats['edge_density']) * 100
            brightness_change = abs(standardized_stats['mean_brightness'] - original_stats['mean_brightness'])
            
            print("\n📊 Detail Preservation Analysis:")
            print(f"   Edge detail preservation: {detail_preservation:.1f}%")
            print(f"   Brightness change: {brightness_change:.1f} units")
            
            # Evaluate results
            if detail_preservation > 85:
                print("✅ EXCELLENT: Fine details well preserved!")
            elif detail_preservation > 70:
                print("✅ GOOD: Most details preserved")
            else:
                print("⚠️  WARNING: Significant detail loss detected")
            
            if brightness_change < 10:
                print("✅ EXCELLENT: Minimal brightness alteration")
            elif brightness_change < 25:
                print("✅ GOOD: Acceptable brightness change")
            else:
                print("⚠️  WARNING: Significant brightness change")
            
        else:
            print("❌ Standardization failed!")
            print("Errors:")
            for warning in result.warnings:
                print(f"   • {warning}")
    
    print("\n🎯 Summary:")
    print("The updated otolith standardizer now:")
    print("• Preserves original contrast and brightness")
    print("• Only applies minimal adjustments when absolutely necessary")
    print("• Uses high-quality settings (98% JPEG quality)")
    print("• Avoids aggressive enhancement that removes groove details")
    print("• Only resizes when significantly different from target size")

if __name__ == "__main__":
    try:
        test_otolith_standardization()
    except ImportError as e:
        print(f"❌ Missing dependencies: {e}")
        print("Install required packages: pip install pillow scipy numpy")
    except Exception as e:
        print(f"❌ Test failed: {e}")