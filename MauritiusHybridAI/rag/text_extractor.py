import fitz
import os
import pickle

def extract_text_chunks():
    chunks = []
    metadata = []

    for file in os.listdir("data/textbooks"):
        if file.endswith(".pdf"):
            doc = fitz.open(os.path.join("data/textbooks", file))
            for page_num, page in enumerate(doc):
                text = page.get_text()
                words = text.split()
                for i in range(0, len(words), 200):
                    chunk = " ".join(words[i:i+200])
                    chunks.append(chunk)
                    metadata.append({
                        "source": file,
                        "page": page_num,
                        "content": chunk
                    })

    with open("models/text_metadata.pkl", "wb") as f:
        pickle.dump(metadata, f)

    return chunks