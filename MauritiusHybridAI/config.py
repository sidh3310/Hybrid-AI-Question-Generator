"""
Configuration Settings for Mauritius Hybrid AI
History & Geography Question Generation System
"""

import os

# Base paths
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
MODELS_DIR = os.path.join(BASE_DIR, "models")
IMAGES_DIR = os.path.join(BASE_DIR, "static", "images")
TEXTBOOKS_DIR = os.path.join(DATA_DIR, "textbooks")

# Text extraction settings
CHUNK_SIZE = 150
CHUNK_OVERLAP = 20
MIN_CHUNK_LENGTH = 50

# Image extraction settings
MIN_IMAGE_WIDTH = 100
MIN_IMAGE_HEIGHT = 100
MAX_IMAGE_SIZE = (800, 600)

# Vector store settings
TEXT_TOP_K = 5
IMAGE_TOP_K = 3

# Question generation settings
QUESTIONS_PER_TOPIC = 5
MARKS_PER_QUESTION = 10

# Age-appropriate settings (7-9 years)
SIMPLE_VOCABULARY = True
MAX_SENTENCE_LENGTH = 20
MIN_OPTIONS = 3
MAX_OPTIONS = 4

# Cognitive levels
COGNITIVE_LEVELS = ["Recall", "Comprehension", "Application"]

# Question types
QUESTION_TYPES = [
    "MCQ",
    "True/False",
    "Fill in the Blank",
    "Short Answer",
    "Matching",
    "Ordering",
    "Image-Essential",
    "Visual Reasoning"
]

# Mauritius-specific topics
MAURITIUS_TOPICS = [
    "Mauritius Independence",
    "Port Louis Capital",
    "Sugar Cane Industry",
    "Le Morne Brabant",
    "Dodo Bird",
    "Flag of Mauritius",
    "Climate and Weather",
    "Map of Mauritius",
    "Neighbouring Islands",
    "Major Cities",
    "Traditional Food",
    "National Festivals",
    "Marine Life",
    "Mountains and Hills",
    "Beaches and Coastline"
]

# Marking settings
TOLERANCE_THRESHOLD = 0.7
FUZZY_MATCHING = True

# Online image search (optional)
UNSPLASH_API_KEY = os.environ.get("UNSPLASH_API_KEY", "")
PEXELS_API_KEY = os.environ.get("PEXELS_API_KEY", "")

# Flask settings
SECRET_KEY = os.environ.get("SECRET_KEY", "mauritius-hybrid-ai-2024")
DEBUG = True
