# Hybrid AI Question Generator

A Flask-based AI application that generates quiz questions from History and Geography textbooks for Mauritius students (PSAC exams).

## Features

- Extract text and images from PDF textbooks
- AI-powered question generation using RAG (Retrieval Augmented Generation)
- Online image search for relevant visuals
- Interactive quiz interface
- Supports Grade 4, 5, and 6 History & Geography

## Tech Stack

- Python 3.x
- Flask
- LangChain
- ChromaDB (vector database)
- OpenAI GPT API
- PyMuPDF (PDF extraction)

## Installation

```
bash
pip install -r requirements.txt
```

## Usage

```
bash
python app.py
```

Then open http://localhost:5000 in your browser.

## Project Structure

- `MauritiusHybridAI/` - Main application code
  - `app.py` - Flask web application
  - `build_knowledge_base.py` - Knowledge base builder
  - `config.py` - Configuration settings
  - `rag/` - RAG pipeline components
  - `templates/` - HTML templates
  - `static/` - Static files (CSS, images)

## License

MIT
