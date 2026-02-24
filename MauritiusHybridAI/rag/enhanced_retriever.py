"""
Enhanced RAG Retriever
Implements text and image retrieval over dual FAISS indices.
Integrates with LLM for grounded generation with source citations.
"""

import faiss
import numpy as np
import pickle
import json
import os
from typing import List, Dict, Any, Tuple, Optional
from sentence_transformers import SentenceTransformer


class EnhancedRetriever:
    """Enhanced retriever with text and image search capabilities."""
    
    def __init__(self, models_dir: str = "MauritiusHybridAI/models"):
        self.models_dir = models_dir
        
        # Load indices and metadata
        self.text_index = None
        self.text_metadata = None
        self.image_index = None
        self.image_metadata = None
        
        # SentenceTransformer model for query encoding
        self.text_model = None
        
        self._load_indices()
    
    def _load_indices(self):
        """Load FAISS indices and metadata."""
        
        # Load text index
        text_index_file = os.path.join(self.models_dir, "text_index.faiss")
        text_meta_file = os.path.join(self.models_dir, "text_metadata.pkl")
        
        if os.path.exists(text_index_file):
            self.text_index = faiss.read_index(text_index_file)
            print(f"✓ Loaded text index: {self.text_index.ntotal} vectors")
        
        if os.path.exists(text_meta_file):
            with open(text_meta_file, "rb") as f:
                self.text_metadata = pickle.load(f)
            print(f"✓ Loaded text metadata: {len(self.text_metadata)} entries")
        
        # Load image index
        image_index_file = os.path.join(self.models_dir, "image_index.faiss")
        image_meta_file = os.path.join(self.models_dir, "image_metadata.pkl")
        
        if os.path.exists(image_index_file):
            self.image_index = faiss.read_index(image_index_file)
            print(f"✓ Loaded image index: {self.image_index.ntotal} vectors")
        
        if os.path.exists(image_meta_file):
            with open(image_meta_file, "rb") as f:
                self.image_metadata = pickle.load(f)
            print(f"✓ Loaded image metadata: {len(self.image_metadata)} entries")
    
    def init_text_model(self):
        """Initialize SentenceTransformer model."""
        if not self.text_model:
            self.text_model = SentenceTransformer('all-MiniLM-L6-v2')
    
    def retrieve_text(self, query: str, top_k: int = 5) -> List[Dict[str, Any]]:
        """Retrieve relevant text passages for a query."""
        
        if not self.text_index or not self.text_metadata:
            return []
        
        if not self.text_model:
            self.init_text_model()
        
        # Encode query
        query_embedding = self.text_model.encode([query], show_progress_bar=False)
        
        # Search
        distances, indices = self.text_index.search(
            np.array(query_embedding).astype('float32'), 
            min(top_k, self.text_index.ntotal)
        )
        
        # Get results with metadata
        results = []
        for i, idx in enumerate(indices[0]):
            if idx < len(self.text_metadata):
                result = {
                    "content": self.text_metadata[idx].get("content", ""),
                    "source": self.text_metadata[idx].get("source", ""),
                    "page": self.text_metadata[idx].get("page", 0),
                    "chunk_id": self.text_metadata[idx].get("chunk_id", ""),
                    "distance": float(distances[0][i]),
                    "relevance_score": 1.0 / (1.0 + distances[0][i])  # Convert distance to score
                }
                results.append(result)
        
        return results
    
    def retrieve_images(self, query: str, top_k: int = 3) -> List[Dict[str, Any]]:
        """Retrieve relevant images for a query."""
        
        if not self.image_index or not self.image_metadata:
            return []
        
        if not self.text_model:
            self.init_text_model()
        
        # For image search, we'll use text-based similarity initially
        # (Using CLIP for actual image-to-image would require additional setup)
        
        # Search using text descriptions in metadata
        image_descriptions = [
            meta.get("caption", "") + " " + meta.get("source", "")
            for meta in self.image_metadata
        ]
        
        if not image_descriptions:
            return []
        
        # Encode query and image descriptions
        query_embedding = self.text_model.encode([query], show_progress_bar=False)
        desc_embeddings = self.text_model.encode(image_descriptions, show_progress_bar=False)
        
        # Use text index for similarity search
        temp_index = faiss.IndexFlatL2(desc_embeddings.shape[1])
        temp_index.add(desc_embeddings)
        
        distances, indices = temp_index.search(
            np.array(query_embedding).astype('float32'),
            min(top_k, len(self.image_metadata))
        )
        
        # Get results with metadata
        results = []
        for i, idx in enumerate(indices[0]):
            if idx < len(self.image_metadata):
                result = {
                    "filename": self.image_metadata[idx].get("filename", ""),
                    "source": self.image_metadata[idx].get("source", ""),
                    "page": self.image_metadata[idx].get("page", 0),
                    "caption": self.image_metadata[idx].get("caption", ""),
                    "width": self.image_metadata[idx].get("width", 0),
                    "height": self.image_metadata[idx].get("height", 0),
                    "distance": float(distances[0][i]),
                    "relevance_score": 1.0 / (1.0 + distances[0][i])
                }
                results.append(result)
        
        return results
    
    def retrieve_all(self, query: str, text_top_k: int = 5, image_top_k: int = 3) -> Dict[str, Any]:
        """Retrieve both text and images for a query."""
        
        text_results = self.retrieve_text(query, text_top_k)
        image_results = self.retrieve_images(query, image_top_k)
        
        return {
            "query": query,
            "text_results": text_results,
            "image_results": image_results,
            "has_images": len(image_results) > 0
        }
    
    def get_source_citations(self, results: Dict[str, Any]) -> List[str]:
        """Generate source citations from retrieval results."""
        
        citations = []
        
        # Text citations
        for i, text in enumerate(results.get("text_results", []), 1):
            source = text.get("source", "Unknown")
            page = text.get("page", 0)
            citations.append(f"[Text {i}] {source}, Page {page}")
        
        # Image citations
        for i, img in enumerate(results.get("image_results", []), 1):
            source = img.get("source", "Unknown")
            page = img.get("page", 0)
            citations.append(f"[Image {i}] {source}, Page {page}")
        
        return citations


def main():
    """Test the retriever."""
    
    retriever = EnhancedRetriever()
    
    # Test queries
    test_queries = [
        "Mauritius independence",
        "Le Phare du Morne",
        "Sugar cane industry",
        "Port Louis capital"
    ]
    
    print("\n" + "=" * 60)
    print("TESTING RAG RETRIEVER")
    print("=" * 60)
    
    for query in test_queries:
        print(f"\n\nQuery: {query}")
        print("-" * 40)
        
        results = retriever.retrieve_all(query)
        
        print(f"\nText Results ({len(results['text_results'])}):")
        for i, text in enumerate(results["text_results"][:2], 1):
            print(f"  {i}. {text['content'][:100]}...")
            print(f"     Source: {text['source']}, Page {text['page']}")
            print(f"     Relevance: {text['relevance_score']:.3f}")
        
        print(f"\nImage Results ({len(results['image_results'])}):")
        for i, img in enumerate(results["image_results"][:2], 1):
            print(f"  {i}. {img['filename']}")
            print(f"     Source: {img['source']}, Page {img['page']}")
        
        # Print citations
        citations = retriever.get_source_citations(results)
        print(f"\nCitations:")
        for cit in citations:
            print(f"  - {cit}")


if __name__ == "__main__":
    main()
