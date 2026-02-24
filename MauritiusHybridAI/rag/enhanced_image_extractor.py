"""
Enhanced Image Extractor with Quality Filtering and Caption Generation
Extracts images from PDFs with metadata, quality filters, and generates captions.
"""

import fitz
import os
import pickle
import json
from PIL import Image
import io
from typing import List, Dict, Any, Tuple
import hashlib


class EnhancedImageExtractor:
    """Extracts images from PDFs with quality filtering and metadata."""
    
    # Minimum quality thresholds
    MIN_WIDTH = 100
    MIN_HEIGHT = 100
    MIN_QUALITY_SIZE = 1024  # bytes
    
    # Child-friendly image categories
    SAFE_CATEGORIES = ['map', 'flag', 'animal', 'plant', 'building', 'landmark', 
                       'people', 'food', 'festival', 'transport', 'nature', 'sea']
    
    def __init__(self, textbooks_dir: str = "MauritiusHybridAI/data/textbooks",
                 images_dir: str = "MauritiusHybridAI/static/images",
                 output_dir: str = "MauritiusHybridAI/models"):
        self.textbooks_dir = textbooks_dir
        self.images_dir = images_dir
        self.output_dir = output_dir
        
        os.makedirs(images_dir, exist_ok=True)
        os.makedirs(output_dir, exist_ok=True)
    
    def calculate_image_hash(self, image_bytes: bytes) -> str:
        """Calculate MD5 hash of image for deduplication."""
        return hashlib.md5(image_bytes).hexdigest()
    
    def check_quality(self, img: Image.Image) -> Tuple[bool, str]:
        """Check if image meets quality thresholds."""
        width, height = img.size
        
        if width < self.MIN_WIDTH or height < self.MIN_HEIGHT:
            return False, f"Too small: {width}x{height}"
        
        # Check aspect ratio (reject extremely elongated images)
        aspect_ratio = max(width, height) / min(width, height)
        if aspect_ratio > 20:
            return False, f"Bad aspect ratio: {aspect_ratio:.1f}"
        
        # Check if image is not just solid color or very simple
        if img.mode == 'P':  # Palette mode
            if len(img.getcolors()) <= 2:
                return False, "Too simple (solid color)"
        
        return True, "OK"
    
    def resize_for_display(self, img: Image.Image, max_size: Tuple[int, int] = (800, 600)) -> Image.Image:
        """Resize image while maintaining aspect ratio."""
        img.thumbnail(max_size, Image.Resampling.LANCZOS)
        return img
    
    def generate_caption(self, img: Image.Image, page_context: str = "", source: str = "") -> str:
        """Generate a basic caption based on image properties and context."""
        width, height = img.size
        caption_parts = []
        
        # Add source info
        if source:
            caption_parts.append(f"From: {source}")
        
        # Add dimensions
        caption_parts.append(f"Size: {width}x{height}")
        
        # Add color info
        if img.mode == 'RGB':
            caption_parts.append("Color image")
        elif img.mode == 'L':
            caption_parts.append("Black and white")
        
        # Try to extract context from nearby text if available
        if page_context:
            # Extract potential keywords
            keywords = ['map', 'flag', 'chart', 'graph', 'picture', 'photo', 'image']
            for kw in keywords:
                if kw.lower() in page_context.lower():
                    caption_parts.append(f"Type: {kw}")
                    break
        
        return " | ".join(caption_parts)
    
    def process_image(self, img: Image.Image, xref: int, doc: fitz.Document, 
                      page_index: int, filename: str) -> Dict[str, Any]:
        """Process a single image with quality checks."""
        
        # Get image info
        img_info = doc.extract_image(xref)
        img_bytes = img_info["image"]
        img_ext = img_info["ext"]
        
        # Create PIL Image
        try:
            pil_img = Image.open(io.BytesIO(img_bytes))
        except Exception as e:
            return None
        
        # Check quality
        is_valid, reason = self.check_quality(pil_img)
        if not is_valid:
            return None
        
        # Calculate hash for deduplication
        img_hash = self.calculate_image_hash(img_bytes)
        
        # Generate unique filename
        img_name = f"{filename}_{page_index}_{xref}_{img_hash[:8]}.{img_ext}"
        img_path = os.path.join(self.images_dir, img_name)
        
        # Resize and save
        pil_img = self.resize_for_display(pil_img)
        pil_img.save(img_path, quality=85, optimize=True)
        
        # Get file size
        file_size = os.path.getsize(img_path)
        
        # Generate caption
        caption = self.generate_caption(pil_img, source=filename)
        
        return {
            "filename": img_name,
            "path": img_path,
            "source": filename,
            "page": page_index + 1,
            "xref": xref,
            "width": pil_img.width,
            "height": pil_img.height,
            "mode": pil_img.mode,
            "format": img_ext,
            "size_bytes": file_size,
            "hash": img_hash,
            "caption": caption
        }
    
    def process_page_images(self, page: fitz.Page, page_index: int, 
                            doc: fitz.Document, filename: str) -> List[Dict[str, Any]]:
        """Process all images on a single page."""
        images = []
        
        # Try to get image list
        img_list = page.get_images(full=True)
        
        for img_index, img in enumerate(img_list):
            xref = img[0]
            result = self.process_image(img[0], xref, doc, page_index, filename)
            if result:
                images.append(result)
        
        return images
    
    def extract_all(self) -> List[Dict[str, Any]]:
        """Extract all images from all textbooks."""
        all_images = []
        seen_hashes = set()
        
        print("=" * 60)
        print("IMAGE EXTRACTION - History & Geography Textbooks")
        print("=" * 60)
        
        # Get all PDF files
        pdf_files = [f for f in os.listdir(self.textbooks_dir) if f.endswith('.pdf')]
        
        print(f"\nFound {len(pdf_files)} textbooks to process\n")
        
        for filename in sorted(pdf_files):
            doc_path = os.path.join(self.textbooks_dir, filename)
            
            try:
                doc = fitz.open(doc_path)
                print(f"Processing: {filename}")
                
                for page_index in range(len(doc)):
                    page = doc[page_index]
                    page_images = self.process_page_images(
                        page, page_index, doc, filename
                    )
                    
                    # Filter duplicates
                    for img in page_images:
                        if img["hash"] not in seen_hashes:
                            seen_hashes.add(img["hash"])
                            all_images.append(img)
                
                doc.close()
                print(f"  ✓ Extracted images from {filename}")
                
            except Exception as e:
                print(f"  ✗ Error processing {filename}: {str(e)}")
        
        # Save metadata
        output_file = os.path.join(self.output_dir, "enhanced_image_metadata.pkl")
        with open(output_file, "wb") as f:
            pickle.dump(all_images, f)
        
        # Also save as JSON for inspection
        json_file = os.path.join(self.output_dir, "image_metadata.json")
        with open(json_file, "w", encoding="utf-8") as f:
            json.dump(all_images, f, indent=2, ensure_ascii=False)
        
        print(f"\n✓ Image extraction complete!")
        print(f"  - Total unique images: {len(all_images)}")
        print(f"  - Saved to: {self.images_dir}")
        print(f"  - Metadata: {output_file}")
        
        return all_images


def main():
    """Main function to run image extraction."""
    extractor = EnhancedImageExtractor()
    images = extractor.extract_all()
    
    # Print sample
    if images:
        print("\n" + "=" * 60)
        print("SAMPLE EXTRACTED IMAGES")
        print("=" * 60)
        for i, img in enumerate(images[:3]):
            print(f"\n{i+1}. {img['filename']}")
            print(f"   Source: {img['source']}, Page: {img['page']}")
            print(f"   Size: {img['width']}x{img['height']}")
            print(f"   Caption: {img['caption']}")


if __name__ == "__main__":
    main()
