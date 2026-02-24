"""
Enhanced Vector Builder for Multi-Modal Indexing
Builds text embeddings (Sentence-Transformer) and image embeddings (CLIP)
Creates dual FAISS vector stores for text and images.
"""

import faiss
import numpy as np
import pickle
import json
import os
from typing import List, Dict, Any, Tuple
from sentence_transformers import SentenceTransformer
import torch
from PIL import Image


class EnhancedVectorBuilder:
    """Builds dual vector stores for text and images."""
    
    def __init__(self, models_dir: str = "MauritiusHybridAI/models",
                 images_dir: str = "MauritiusHybridAI/static/images"):
        self.models_dir = models_dir
        self.images_dir = images_dir
        os.makedirs(models_dir, exist_ok=True)
        
        # Text embedding model
        self.text_model = None
        # Image embedding model (will use CLIP)
        self.clip_model = None
        self.clip_preprocess = None
        self.clip_device = None
    
    def init_text_model(self):
        """Initialize SentenceTransformer model."""
        print("Loading SentenceTransformer model for text embeddings...")
        # Using a lightweight model suitable for CPU
        self.text_model = SentenceTransformer('all-MiniLM-L6-v2')
        print("  ✓ Text model loaded: all-MiniLM-L6-v2")
    
    def init_clip_model(self):
        """Initialize CLIP model for image embeddings."""
        print("Loading CLIP model for image embeddings...")
        
        # Check for CUDA
        if torch.cuda.is_available():
            self.clip_device = torch.device("cuda")
            print("  - Using GPU for CLIP")
        else:
            self.clip_device = torch.device("cpu")
            print("  - Using CPU for CLIP")
        
        try:
            import open_clip
            self.clip_model, _, self.clip_preprocess = open_clip.create_model_and_transforms(
                "ViT-B-32", pretrained="openai", device=self.clip_device)
            self.clip_model.eval()
            print("  ✓ CLIP model loaded: ViT-B-32 (openai)")
        except Exception as e:
            print(f"  ⚠ OpenCLIP not available, using torchvision: {e}")
            # Fallback to basic image features
            import torchvision.models as models
            self.clip_model = models.resnet18(pretrained=True)
            self.clip_model.eval()
            self.clip_preprocess = None
            self.clip_device = "cpu"
            print("  ✓ Fallback: ResNet18 loaded")
    
    def build_text_index(self, chunks: List[Dict[str, Any]]) -> Tuple[faiss.Index, List[Dict]]:
        """Build FAISS index for text embeddings."""
        
        if not self.text_model:
            self.init_text_model()
        
        print("\n" + "=" * 60)
        print("BUILDING TEXT VECTOR INDEX")
        print("=" * 60)
        
        # Extract texts
        texts = [chunk["content"] for chunk in chunks]
        
        print(f"Encoding {len(texts)} text chunks...")
        
        # Generate embeddings in batches for memory efficiency
        batch_size = 32
        all_embeddings = []
        
        for i in range(0, len(texts), batch_size):
            batch = texts[i:i+batch_size]
            embeddings = self.text_model.encode(batch, show_progress_bar=False)
            all_embeddings.append(embeddings)
            
            if (i + batch_size) % 100 == 0:
                print(f"  Processed {min(i+batch_size, len(texts))}/{len(texts)} texts")
        
        embeddings = np.vstack(all_embeddings).astype('float32')
        
        print(f"  Embedding shape: {embeddings.shape}")
        
        # Create FAISS index
        dimension = embeddings.shape[1]
        index = faiss.IndexFlatL2(dimension)
        index.add(embeddings)
        
        print(f"  ✓ Text index built: {index.ntotal} vectors")
        
        # Save index
        index_file = os.path.join(self.models_dir, "text_index.faiss")
        faiss.write_index(index, index_file)
        
        # Save metadata mapping
        metadata = []
        for i, chunk in enumerate(chunks):
            metadata.append({
                "chunk_id": i,
                "source": chunk.get("source", ""),
                "page": chunk.get("page", 0),
                "content": chunk.get("content", "")[:200],  # Store preview
                "word_count": chunk.get("word_count", 0)
            })
        
        meta_file = os.path.join(self.models_dir, "text_metadata.pkl")
        with open(meta_file, "wb") as f:
            pickle.dump(metadata, f)
        
        print(f"  ✓ Saved to: {index_file}")
        
        return index, metadata
    
    def build_image_index(self, images: List[Dict[str, Any]]) -> Tuple[faiss.Index, List[Dict]]:
        """Build FAISS index for image embeddings."""
        
        if not self.clip_model:
            self.init_clip_model()
        
        print("\n" + "=" * 60)
        print("BUILDING IMAGE VECTOR INDEX")
        print("=" * 60)
        
        embeddings = []
        metadata = []
        
        print(f"Encoding {len(images)} images...")
        
        for i, img_info in enumerate(images):
            img_path = os.path.join(self.images_dir, img_info["filename"])
            
            if not os.path.exists(img_path):
                continue
            
            try:
                # Load and preprocess image
                if self.clip_preprocess:
                    img = Image.open(img_path).convert('RGB')
                    img_tensor = self.clip_preprocess(img).unsqueeze(0).to(self.clip_device)
                    
                    with torch.no_grad():
                        emb = self.clip_model.encode_image(img_tensor)
                        emb = emb / emb.norm(dim=-1, keepdim=True)
                else:
                    # Fallback: use basic image features
                    import torchvision.transforms as transforms
                    from torchvision import models
                    
                    transform = transforms.Compose([
                        transforms.Resize((224, 224)),
                        transforms.ToTensor(),
                        transforms.Normalize(mean=[0.485, 0.456, 0.406], 
                                           std=[0.229, 0.224, 0.225])
                    ])
                    
                    img = Image.open(img_path).convert('RGB')
                    img_tensor = transform(img).unsqueeze(0)
                    
                    with torch.no_grad():
                        features = self.clip_model(img_tensor)
                        emb = features.squeeze()
                
                embeddings.append(emb.cpu().numpy())
                
                metadata.append({
                    "image_id": i,
                    "filename": img_info["filename"],
                    "source": img_info.get("source", ""),
                    "page": img_info.get("page", 0),
                    "caption": img_info.get("caption", ""),
                    "width": img_info.get("width", 0),
                    "height": img_info.get("height", 0)
                })
                
                if (i + 1) % 50 == 0:
                    print(f"  Processed {i+1}/{len(images)} images")
                    
            except Exception as e:
                print(f"  ⚠ Error processing {img_info['filename']}: {e}")
        
        if not embeddings:
            print("  ✗ No images processed!")
            return None, []
        
        embeddings = np.vstack(embeddings).astype('float32')
        
        print(f"  Embedding shape: {embeddings.shape}")
        
        # Create FAISS index
        dimension = embeddings.shape[1]
        index = faiss.IndexFlatL2(dimension)
        index.add(embeddings)
        
        print(f"  ✓ Image index built: {index.ntotal} vectors")
        
        # Save index
        index_file = os.path.join(self.models_dir, "image_index.faiss")
        faiss.write_index(index, index_file)
        
        # Save metadata
        meta_file = os.path.join(self.models_dir, "image_metadata.pkl")
        with open(meta_file, "wb") as f:
            pickle.dump(metadata, f)
        
        print(f"  ✓ Saved to: {index_file}")
        
        return index, metadata
    
    def build_all(self, text_chunks: List[Dict], images: List[Dict]):
        """Build both text and image indices."""
        
        print("\n" + "=" * 60)
        print("BUILDING KNOWLEDGE BASE INDICES")
        print("=" * 60)
        
        # Build text index
        text_index, text_meta = self.build_text_index(text_chunks)
        
        # Build image index
        image_index, image_meta = self.build_image_index(images)
        
        print("\n" + "=" * 60)
        print("KNOWLEDGE BASE BUILD COMPLETE")
        print("=" * 60)
        print(f"Text chunks indexed: {text_index.ntotal if text_index else 0}")
        print(f"Images indexed: {image_index.ntotal if image_index else 0}")
        
        return {
            "text_index": text_index,
            "text_metadata": text_meta,
            "image_index": image_index,
            "image_metadata": image_meta
        }


def main():
    """Main function to build indices."""
    
    # Load extracted data
    models_dir = "MauritiusHybridAI/models"
    
    # Load text chunks
    text_file = os.path.join(models_dir, "enhanced_text_metadata.pkl")
    if not os.path.exists(text_file):
        print("Text metadata not found. Run enhanced_text_extractor.py first.")
        return
    
    with open(text_file, "rb") as f:
        text_chunks = pickle.load(f)
    
    # Load images
    image_file = os.path.join(models_dir, "enhanced_image_metadata.pkl")
    if not os.path.exists(image_file):
        print("Image metadata not found. Run enhanced_image_extractor.py first.")
        return
    
    with open(image_file, "rb") as f:
        images = pickle.load(f)
    
    # Build indices
    builder = EnhancedVectorBuilder()
    builder.build_all(text_chunks, images)


if __name__ == "__main__":
    main()
