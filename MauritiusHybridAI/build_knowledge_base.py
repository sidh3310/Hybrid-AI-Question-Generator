"""
Build Knowledge Base Script
Run this script to build the complete knowledge base from textbooks.
Extracts text, images, and builds vector indices.
"""

import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from rag.enhanced_text_extractor import EnhancedTextExtractor
from rag.enhanced_image_extractor import EnhancedImageExtractor
from rag.enhanced_vector_builder import EnhancedVectorBuilder


def main():
    """Build the complete knowledge base."""
    
    print("\n" + "=" * 70)
    print("   MAURITIUS HYBRID AI - KNOWLEDGE BASE BUILDER")
    print("   History & Geography Question Generation System")
    print("=" * 70)
    
    # Step 1: Extract text from PDFs
    print("\n📚 STEP 1: Extracting Text from Textbooks")
    print("-" * 50)
    text_extractor = EnhancedTextExtractor()
    text_chunks = text_extractor.extract_all()
    
    # Step 2: Extract images from PDFs
    print("\n🖼️ STEP 2: Extracting Images from Textbooks")
    print("-" * 50)
    image_extractor = EnhancedImageExtractor()
    images = image_extractor.extract_all()
    
    # Step 3: Build vector indices
    print("\n🔍 STEP 3: Building Vector Indices")
    print("-" * 50)
    vector_builder = EnhancedVectorBuilder()
    vector_builder.build_all(text_chunks, images)
    
    print("\n" + "=" * 70)
    print("   ✅ KNOWLEDGE BASE BUILD COMPLETE!")
    print("=" * 70)
    print(f"\n📊 Summary:")
    print(f"   - Text chunks indexed: {len(text_chunks)}")
    print(f"   - Images indexed: {len(images)}")
    print(f"\n📁 Output directories:")
    print(f"   - Text metadata: MauritiusHybridAI/models/")
    print(f"   - Image metadata: MauritiusHybridAI/models/")
    print(f"   - Images: MauritiusHybridAI/static/images/")
    print("\n🚀 You can now run the application with:")
    print("   python MauritiusHybridAI/app.py")


if __name__ == "__main__":
    main()
