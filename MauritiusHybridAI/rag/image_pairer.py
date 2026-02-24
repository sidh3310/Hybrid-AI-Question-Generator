"""
Image Pairer and Semantic Matching
Handles semantic pairing between questions and images using CLIP/text similarity.
Implements relevance scoring for image-question matching.
"""

import numpy as np
import pickle
import os
from typing import List, Dict, Any, Optional, Tuple
from sentence_transformers import SentenceTransformer
import faiss


class ImagePairer:
    """
    Pairs questions with relevant images using semantic similarity.
    Supports image-essential, visual reasoning, and decorative images.
    """
    
    def __init__(self, models_dir: str = "MauritiusHybridAI/models",
                 images_dir: str = "MauritiusHybridAI/static/images"):
        self.models_dir = models_dir
        self.images_dir = images_dir
        
        # Load models
        self.text_model = None
        self.image_index = None
        self.image_metadata = None
        
        self._load_data()
    
    def _load_data(self):
        """Load image index and metadata."""
        
        # Load image index
        index_file = os.path.join(self.models_dir, "image_index.faiss")
        meta_file = os.path.join(self.models_dir, "image_metadata.pkl")
        
        if os.path.exists(index_file):
            self.image_index = faiss.read_index(index_file)
            print(f"✓ Loaded image index: {self.image_index.ntotal} images")
        
        if os.path.exists(meta_file):
            with open(meta_file, "rb") as f:
                self.image_metadata = pickle.load(f)
            print(f"✓ Loaded image metadata: {len(self.image_metadata)} entries")
    
    def init_text_model(self):
        """Initialize SentenceTransformer model."""
        if not self.text_model:
            self.text_model = SentenceTransformer('all-MiniLM-L6-v2')
            print("✓ Loaded text embedding model")
    
    def encode_text(self, text: str) -> np.ndarray:
        """Encode text to embedding."""
        if not self.text_model:
            self.init_text_model()
        return self.text_model.encode([text], show_progress_bar=False)
    
    def find_similar_images(self, query: str, top_k: int = 5) -> List[Dict[str, Any]]:
        """Find images similar to a text query."""
        
        if not self.image_index or not self.image_metadata:
            return []
        
        if not self.text_model:
            self.init_text_model()
        
        # Encode query
        query_emb = self.encode_text(query)
        
        # Search
        distances, indices = self.image_index.search(
            query_emb.astype('float32'),
            min(top_k, self.image_index.ntotal)
        )
        
        # Get results
        results = []
        for i, idx in enumerate(indices[0]):
            if idx < len(self.image_metadata):
                result = {
                    **self.image_metadata[idx],
                    'distance': float(distances[0][i]),
                    'relevance_score': 1.0 / (1.0 + distances[0][i])
                }
                results.append(result)
        
        return results
    
    def pair_with_question(self, question_text: str, topic: str,
                           question_type: str = "MCQ") -> Dict[str, Any]:
        """
        Pair a question with appropriate images based on type.
        
        Types:
        - image_essential: Image is required to answer the question
        - visual_reasoning: Compare/identify images
        - decorative: Contextual image to support text question
        """
        
        # Combine question and topic for better search
        search_query = f"{topic} {question_text}"
        
        # Find similar images
        similar_images = self.find_similar_images(search_query, top_k=5)
        
        if not similar_images:
            return {
                'has_image': False,
                'question_type': question_type,
                'message': 'No suitable images found'
            }
        
        # Determine pairing strategy based on question type
        if question_type in ["Image-Essential", "Visual Reasoning"]:
            # Need prominent image
            primary_image = similar_images[0]
            
            if question_type == "Visual Reasoning" and len(similar_images) >= 2:
                # Need two images for comparison
                return {
                    'has_image': True,
                    'question_type': question_type,
                    'primary_image': primary_image,
                    'secondary_image': similar_images[1],
                    'relevance_score': (primary_image['relevance_score'] + 
                                       similar_images[1]['relevance_score']) / 2
                }
            
            return {
                'has_image': True,
                'question_type': question_type,
                'primary_image': primary_image,
                'relevance_score': primary_image['relevance_score']
            }
        
        else:
            # Decorative image for text question
            return {
                'has_image': True,
                'question_type': 'decorative',
                'image': similar_images[0],
                'relevance_score': similar_images[0]['relevance_score']
            }
    
    def generate_image_questions(self, topic: str, num_questions: int = 3) -> List[Dict[str, Any]]:
        """Generate image-based questions for a topic."""
        
        # Find relevant images
        similar_images = self.find_similar_images(topic, top_k=10)
        
        if not similar_images:
            return []
        
        questions = []
        
        for i in range(min(num_questions, len(similar_images))):
            img = similar_images[i]
            
            # Generate different types of image questions
            if i % 3 == 0:
                # Image-essential question
                questions.append({
                    'type': 'Image-Essential',
                    'question_text': f"Look at the picture and tell me what you see about {topic}.",
                    'image_filename': img.get('filename', ''),
                    'image_path': f"/static/images/{img.get('filename', '')}",
                    'expected_answer': img.get('caption', '').split('|')[0].strip(),
                    'relevance_score': img.get('relevance_score', 0),
                    'source': img.get('source', ''),
                    'page': img.get('page', 0)
                })
            
            elif i % 3 == 1 and i + 1 < len(similar_images):
                # Visual reasoning - compare two images
                img2 = similar_images[i + 1]
                questions.append({
                    'type': 'Visual Reasoning',
                    'question_text': f"Compare these two pictures. How are they related to {topic}?",
                    'image1_filename': img.get('filename', ''),
                    'image1_path': f"/static/images/{img.get('filename', '')}",
                    'image2_filename': img2.get('filename', ''),
                    'image2_path': f"/static/images/{img2.get('filename', '')}",
                    'expected_answer': "Both images show different aspects of " + topic,
                    'relevance_score': (img.get('relevance_score', 0) + img2.get('relevance_score', 0)) / 2,
                    'source': f"{img.get('source', '')}, {img2.get('source', '')}"
                })
            
            else:
                # Image label question
                questions.append({
                    'type': 'Image Label',
                    'question_text': f"What is the name of this place shown in the picture about {topic}?",
                    'image_filename': img.get('filename', ''),
                    'image_path': f"/static/images/{img.get('filename', '')}",
                    'expected_answer': img.get('caption', '').split('|')[0].strip() or topic,
                    'relevance_score': img.get('relevance_score', 0),
                    'source': img.get('source', ''),
                    'page': img.get('page', 0)
                })
        
        return questions
    
    def calculate_relevance_scores(self, questions: List[Dict], 
                                   images: List[Dict]) -> List[float]:
        """Calculate relevance scores between questions and images."""
        
        if not questions or not images:
            return []
        
        scores = []
        
        for q in questions:
            q_text = q.get('question_text', '') + ' ' + q.get('topic', '')
            
            # Encode question
            q_emb = self.encode_text(q_text)
            
            # Get best matching image score
            best_score = 0
            for img in images:
                img_desc = img.get('caption', '') + ' ' + img.get('source', '')
                img_emb = self.encode_text(img_desc)
                
                # Calculate cosine similarity (using L2 distance)
                distance = np.linalg.norm(q_emb - img_emb)
                score = 1.0 / (1.0 + distance)
                
                if score > best_score:
                    best_score = score
            
            scores.append(best_score)
        
        return scores


def main():
    """Test the image pairer."""
    
    pairer = ImagePairer()
    
    print("=" * 60)
    print("TESTING IMAGE PAIRER")
    print("=" * 60)
    
    # Test finding similar images
    topic = "Mauritius flag"
    
    print(f"\nFinding images for topic: {topic}")
    similar = pairer.find_similar_images(topic, top_k=5)
    
    print(f"\nFound {len(similar)} similar images:")
    for i, img in enumerate(similar[:3], 1):
        print(f"  {i}. {img.get('filename', 'N/A')}")
        print(f"     Relevance: {img.get('relevance_score', 0):.3f}")
        print(f"     Caption: {img.get('caption', 'N/A')}")
    
    # Test pairing with question
    print("\n\nTesting question-image pairing:")
    result = pairer.pair_with_question(
        "What is the capital of Mauritius?",
        "Port Louis",
        "MCQ"
    )
    print(f"\nPairing result: {result}")
    
    # Test generating image questions
    print("\n\nGenerating image questions:")
    img_questions = pairer.generate_image_questions("Mauritius", num_questions=3)
    
    print(f"\nGenerated {len(img_questions)} image questions:")
    for i, q in enumerate(img_questions, 1):
        print(f"\n{i}. Type: {q['type']}")
        print(f"   Question: {q['question_text'][:60]}...")
        print(f"   Image: {q.get('image_filename', 'N/A')}")


if __name__ == "__main__":
    main()
