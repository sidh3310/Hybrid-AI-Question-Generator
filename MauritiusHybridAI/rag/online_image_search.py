"""
Online Image Search for Open-License Images
Searches open-license image sources (Unsplash, Pexels, Wikimedia Commons)
for child-friendly, culturally appropriate images.
"""

import requests
import os
import json
from typing import List, Dict, Any, Optional
from PIL import Image
import io
import hashlib


class OnlineImageSearch:
    """
    Searches for open-license images for educational content.
    Focuses on child-friendly, Mauritius-relevant images.
    """
    
    # Open license image sources
    UNSPLASH_API = "https://api.unsplash.com/search/photos"
    PEXELS_API = "https://api.pexels.com/v1/search"
    
    # Child-friendly search terms for Mauritius
    MAURITIUS_TOPICS = {
        'flag': ['mauritius flag', 'national flag', 'tricolor'],
        'dodo': ['dodo bird', 'extinct bird', 'mauritius wildlife'],
        'beach': ['mauritius beach', 'tropical beach', 'white sand beach'],
        'mountain': ['mauritius mountain', 'le morne', 'peter botte'],
        'sugarcane': ['sugarcane field', 'sugar cane', 'harvest'],
        'tea': ['tea plantation', 'tea leaves', 'tea garden'],
        'port_louis': ['port louis harbor', 'mauritius capital', 'city port'],
        'market': ['mauritius market', 'local market', 'street market'],
        'fishing': ['fishing boat mauritius', 'traditional fishing', 'ocean'],
        'nature': ['mauritius nature', 'tropical nature', 'island landscape'],
        'culture': ['mauritius culture', 'traditional dress', 'festivals'],
        'animals': ['mauritius wildlife', 'tropical animals', 'birds']
    }
    
    # Unsafe content filters
    BLOCKED_TERMS = [
        'weapon', 'gun', 'knife', 'blood', 'war', 'accident',
        'nude', 'naked', 'adult', 'alcohol', 'cigarette'
    ]
    
    def __init__(self, images_dir: str = "MauritiusHybridAI/static/online_images",
                 api_keys: Optional[Dict] = None):
        self.images_dir = images_dir
        self.api_keys = api_keys or {}
        
        os.makedirs(images_dir, exist_ok=True)
    
    def is_child_friendly(self, description: str, tags: List[str]) -> bool:
        """Check if image is appropriate for children."""
        
        text = (description + " " + " ".join(tags)).lower()
        
        for term in self.BLOCKED_TERMS:
            if term in text:
                return False
        
        return True
    
    def download_image(self, url: str, filename: str) -> Optional[str]:
        """Download an image from URL."""
        
        try:
            response = requests.get(url, timeout=10)
            if response.status_code == 200:
                # Verify it's an image
                img = Image.open(io.BytesIO(response.content))
                
                # Resize for web
                img.thumbnail((800, 600), Image.Resampling.LANCZOS)
                
                # Save
                filepath = os.path.join(self.images_dir, filename)
                img.save(filepath, quality=85, optimize=True)
                
                return filepath
        except Exception as e:
            print(f"Error downloading {url}: {e}")
        
        return None
    
    def search_unsplash(self, query: str, per_page: int = 5) -> List[Dict[str, Any]]:
        """Search Unsplash for images."""
        
        if 'unsplash' not in self.api_keys:
            print("Unsplash API key not provided")
            return []
        
        headers = {
            "Authorization": f"Client-ID {self.api_keys['unsplash']}"
        }
        
        params = {
            "query": query,
            "per_page": per_page,
            "orientation": "landscape"
        }
        
        try:
            response = requests.get(self.UNSPLASH_API, headers=headers, params=params)
            if response.status_code == 200:
                data = response.json()
                results = []
                
                for photo in data.get('results', []):
                    if self.is_child_friendly(photo.get('description', ''), photo.get('tags', [])):
                        results.append({
                            'source': 'unsplash',
                            'url': photo['urls']['regular'],
                            'thumb_url': photo['urls']['thumb'],
                            'description': photo.get('description', photo.get('alt_description', '')),
                            'author': photo['user']['name'],
                            'license': 'Unsplash License'
                        })
                
                return results
        except Exception as e:
            print(f"Unsplash search error: {e}")
        
        return []
    
    def search_pexels(self, query: str, per_page: int = 5) -> List[Dict[str, Any]]:
        """Search Pexels for images."""
        
        if 'pexels' not in self.api_keys:
            print("Pexels API key not provided")
            return []
        
        headers = {
            "Authorization": self.api_keys['pexels']
        }
        
        params = {
            "query": query,
            "per_page": per_page,
            "orientation": "landscape"
        }
        
        try:
            response = requests.get(self.PEXELS_API, headers=headers, params=params)
            if response.status_code == 200:
                data = response.json()
                results = []
                
                for photo in data.get('photos', []):
                    if self.is_child_friendly(photo.get('alt', ''), []):
                        results.append({
                            'source': 'pexels',
                            'url': photo['src']['original'],
                            'thumb_url': photo['src']['tiny'],
                            'description': photo.get('alt', ''),
                            'author': photo['photographer'],
                            'license': 'Pexels License'
                        })
                
                return results
        except Exception as e:
            print(f"Pexels search error: {e}")
        
        return []
    
    def search_wikimedia(self, query: str, max_results: int = 5) -> List[Dict[str, Any]]:
        """Search Wikimedia Commons for images (no API key needed)."""
        
        # Wikimedia Commons API
        url = "https://commons.wikimedia.org/w/api.php"
        
        params = {
            "action": "query",
            "list": "search",
            "srsearch": f"{query} mauritius",
            "srlimit": max_results,
            "format": "json",
            "origin": "*"
        }
        
        try:
            response = requests.get(url, params=params)
            if response.status_code == 200:
                data = response.json()
                results = []
                
                for item in data.get('query', {}).get('search', []):
                    # Get image info
                    page_id = item['pageid']
                    info_url = f"{url}?action=query&pageids={page_id}&prop=imageinfo&iilimit=1&iiurlwidth=800&format=json&origin=*"
                    
                    info_response = requests.get(info_url)
                    if info_response.status_code == 200:
                        info_data = info_response.json()
                        page_info = info_data.get('query', {}).get('pages', {}).get(str(page_id), {})
                        image_info = page_info.get('imageinfo', [{}])[0]
                        
                        if image_info.get('thumburl'):
                            results.append({
                                'source': 'wikimedia',
                                'url': image_info.get('thumburl'),
                                'description': item['snippet'].replace('<br />', ' '),
                                'author': image_info.get('user', 'Unknown'),
                                'license': 'CC-BY-SA or Public Domain'
                            })
                
                return results
        except Exception as e:
            print(f"Wikimedia search error: {e}")
        
        return []
    
    def search_mauritius_topic(self, topic: str, max_images: int = 3) -> List[Dict[str, Any]]:
        """Search for a Mauritius-related topic."""
        
        # Map topic to search terms
        search_terms = self.MAURITIUS_TOPICS.get(topic.lower(), [topic])
        
        all_results = []
        
        # Try Wikimedia first (no API key needed)
        for term in search_terms[:2]:
            results = self.search_wikimedia(term, max_results=max_images)
            all_results.extend(results)
        
        # Try Unsplash if API key provided
        if 'unsplash' in self.api_keys:
            for term in search_terms[:2]:
                results = self.search_unsplash(term, per_page=max_images)
                all_results.extend(results)
        
        # Try Pexels if API key provided
        if 'pexels' in self.api_keys:
            for term in search_terms[:2]:
                results = self.search_pexels(term, per_page=max_images)
                all_results.extend(results)
        
        # Remove duplicates based on URL
        seen_urls = set()
        unique_results = []
        for r in all_results:
            if r['url'] not in seen_urls:
                seen_urls.add(r['url'])
                unique_results.append(r)
        
        return unique_results[:max_images]
    
    def download_topic_images(self, topic: str, max_images: int = 3) -> List[Dict[str, Any]]:
        """Download images for a topic."""
        
        print(f"\nSearching for images: {topic}")
        
        # Search for images
        results = self.search_mauritius_topic(topic, max_images)
        
        downloaded = []
        
        for i, result in enumerate(results):
            # Generate filename
            filename = f"{topic}_{i+1}_{result['source']}.jpg"
            filepath = self.download_image(result['url'], filename)
            
            if filepath:
                downloaded.append({
                    'filename': os.path.basename(filepath),
                    'filepath': filepath,
                    'source': result['source'],
                    'description': result.get('description', ''),
                    'author': result.get('author', 'Unknown'),
                    'license': result.get('license', '')
                })
                print(f"  ✓ Downloaded: {filename}")
            else:
                print(f"  ✗ Failed: {result['url']}")
        
        return downloaded


def main():
    """Test the image search."""
    
    searcher = OnlineImageSearch()
    
    # Test with Mauritius topics
    topics = ['flag', 'dodo', 'beach']
    
    print("=" * 60)
    print("TESTING ONLINE IMAGE SEARCH")
    print("=" * 60)
    
    for topic in topics:
        print(f"\n--- Topic: {topic} ---")
        results = searcher.search_mauritius_topic(topic)
        
        print(f"Found {len(results)} images:")
        for r in results:
            print(f"  - Source: {r['source']}")
            print(f"    Description: {r.get('description', 'N/A')[:50]}")
            print(f"    License: {r.get('license', 'N/A')}")


if __name__ == "__main__":
    main()
