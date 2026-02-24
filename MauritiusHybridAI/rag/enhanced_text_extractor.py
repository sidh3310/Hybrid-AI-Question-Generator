"""
Enhanced Text Extractor for Knowledge Base
Extracts and preprocesses text from History & Geography textbooks with metadata.
"""

import fitz
import os
import pickle
import json
import re
from typing import List, Dict, Any


class EnhancedTextExtractor:
    """Extracts text from PDFs with improved chunking and metadata."""
    
    def __init__(self, textbooks_dir: str = "MauritiusHybridAI/data/textbooks", 
                 output_dir: str = "MauritiusHybridAI/models"):
        self.textbooks_dir = textbooks_dir
        self.output_dir = output_dir
        os.makedirs(output_dir, exist_ok=True)
        
        # Age-appropriate vocabulary for Mauritius History & Geography (Grade 4-6)
        self.simplified_words = {
            'government': 'leaders', 'population': 'people', 'economy': 'money work',
            'agriculture': 'farming', 'industry': 'making things', 'export': 'sell to other countries',
            'import': 'buy from other countries', 'currency': 'money', 'tourism': 'visitors',
            'manufacturing': 'factory work', 'resources': 'things we have', 'geography': 'land and sea',
            'history': 'what happened before', 'independence': 'free from rules',
            'colonial': 'old rule by other country', 'settlement': 'where people live',
            'environment': 'nature around us', 'climate': 'weather', 'vegetation': 'plants',
            'coastal': 'near the sea', 'mountainous': 'hilly areas', 'plateau': 'flat high land'
        }
    
    def clean_text(self, text: str) -> str:
        """Clean and normalize text."""
        # Remove excessive whitespace
        text = re.sub(r'\s+', ' ', text)
        # Remove special characters but keep basic punctuation
        text = re.sub(r'[^\w\s.,!?;:\'\"-]', '', text)
        return text.strip()
    
    def detect_section(self, text: str) -> str:
        """Detect if text is a heading or section."""
        text = text.strip()
        # Check for common section headers in textbooks
        if text.isupper() and len(text) < 100:
            return "heading"
        if text.startswith(('Chapter', 'Lesson', 'Unit', 'Topic', 'Section')):
            return "heading"
        return "content"
    
    def extract_chunks(self, text: str, chunk_size: int = 150, overlap: int = 20) -> List[str]:
        """Extract overlapping text chunks for better context."""
        words = text.split()
        chunks = []
        
        for i in range(0, len(words), chunk_size - overlap):
            chunk = " ".join(words[i:i + chunk_size])
            if len(chunk) > 50:  # Skip very short chunks
                chunks.append(chunk)
        
        return chunks
    
    def process_page(self, page: fitz.Page, page_num: int, doc_name: str) -> List[Dict[str, Any]]:
        """Process a single page and extract structured data."""
        results = []
        
        # Get text with blocks
        blocks = page.get_text("blocks")
        
        for block in blocks:
            text = self.clean_text(block[4])
            
            if len(text) < 30:  # Skip very short blocks
                continue
            
            section_type = self.detect_section(text)
            
            # Extract metadata
            metadata = {
                "source": doc_name,
                "page": page_num + 1,  # 1-indexed for readability
                "type": section_type,
                "content": text,
                "char_count": len(text),
                "word_count": len(text.split())
            }
            
            results.append(metadata)
        
        return results
    
    def process_document(self, doc_path: str) -> List[Dict[str, Any]]:
        """Process a single PDF document."""
        doc_name = os.path.basename(doc_path)
        results = []
        
        try:
            doc = fitz.open(doc_path)
            
            for page_num, page in enumerate(doc):
                page_results = self.process_page(page, page_num, doc_name)
                results.extend(page_results)
                
            doc.close()
            print(f"  ✓ Processed {doc_name}: {len(results)} text blocks")
            
        except Exception as e:
            print(f"  ✗ Error processing {doc_name}: {str(e)}")
        
        return results
    
    def create_chunked_data(self, metadata: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Create overlapping chunks from extracted text with metadata."""
        chunked_data = []
        
        for i, item in enumerate(metadata):
            # Create chunks from each text block
            chunks = self.extract_chunks(item["content"])
            
            for j, chunk in enumerate(chunks):
                chunked_data.append({
                    "source": item["source"],
                    "page": item["page"],
                    "type": item["type"],
                    "content": chunk,
                    "chunk_id": f"{item['source']}_{item['page']}_{j}",
                    "word_count": len(chunk.split()),
                    # Keep context from surrounding blocks
                    "prev_context": metadata[i-1]["content"] if i > 0 else "",
                    "next_context": metadata[i+1]["content"] if i < len(metadata) - 1 else ""
                })
        
        return chunked_data
    
    def extract_all(self) -> List[Dict[str, Any]]:
        """Extract text from all textbooks."""
        all_metadata = []
        
        print("=" * 60)
        print("TEXT EXTRACTION - History & Geography Textbooks")
        print("=" * 60)
        
        # Get all PDF files
        pdf_files = [f for f in os.listdir(self.textbooks_dir) if f.endswith('.pdf')]
        
        print(f"\nFound {len(pdf_files)} textbooks to process\n")
        
        for filename in sorted(pdf_files):
            doc_path = os.path.join(self.textbooks_dir, filename)
            metadata = self.process_document(doc_path)
            all_metadata.extend(metadata)
        
        # Create chunked data for better RAG performance
        print(f"\nCreating overlapping chunks...")
        chunked_data = self.create_chunked_data(all_metadata)
        
        # Save metadata
        output_file = os.path.join(self.output_dir, "enhanced_text_metadata.pkl")
        with open(output_file, "wb") as f:
            pickle.dump(chunked_data, f)
        
        # Also save as JSON for inspection
        json_file = os.path.join(self.output_dir, "text_metadata.json")
        with open(json_file, "w", encoding="utf-8") as f:
            json.dump(chunked_data, f, indent=2, ensure_ascii=False)
        
        print(f"\n✓ Text extraction complete!")
        print(f"  - Total text blocks: {len(all_metadata)}")
        print(f"  - Total chunks: {len(chunked_data)}")
        print(f"  - Saved to: {output_file}")
        
        return chunked_data


def main():
    """Main function to run text extraction."""
    extractor = EnhancedTextExtractor()
    chunks = extractor.extract_all()
    
    # Print sample
    if chunks:
        print("\n" + "=" * 60)
        print("SAMPLE EXTRACTED TEXT")
        print("=" * 60)
        sample = chunks[0]
        print(f"Source: {sample['source']}")
        print(f"Page: {sample['page']}")
        print(f"Content: {sample['content'][:200]}...")


if __name__ == "__main__":
    main()
