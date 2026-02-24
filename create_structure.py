import os

PROJECT = "MauritiusHybridAI"

folders = [
    PROJECT,
    f"{PROJECT}/data",
    f"{PROJECT}/data/textbooks",
    f"{PROJECT}/data/images",
    f"{PROJECT}/models",
    f"{PROJECT}/rag",
    f"{PROJECT}/templates",
    f"{PROJECT}/static",
    f"{PROJECT}/static/images",
    f"{PROJECT}/static/js",
]

files = [
    "app.py",
    "requirements.txt",
    "config.py",
    "rag/text_extractor.py",
    "rag/image_extractor.py",
    "rag/vector_builder.py",
    "rag/retriever.py",
    "rag/generator.py",
    "rag/marker.py",
    "templates/index.html",
    "templates/quiz.html",
    "static/style.css",
    "static/js/dragdrop.js"
]

def create():
    for folder in folders:
        os.makedirs(folder, exist_ok=True)

    for file in files:
        path = f"{PROJECT}/{file}"
        if not os.path.exists(path):
            with open(path, "w", encoding="utf-8") as f:
                f.write("")
    print("✅ Full Hybrid AI project created.")

if __name__ == "__main__":
    create()