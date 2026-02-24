import faiss
import pickle
import numpy as np
from sentence_transformers import SentenceTransformer

text_index = faiss.read_index("models/text_index.faiss")
with open("models/text_metadata.pkl", "rb") as f:
    metadata = pickle.load(f)

model = SentenceTransformer("all-MiniLM-L6-v2")

def retrieve_text(query):
    q_emb = model.encode([query])
    _, indices = text_index.search(np.array(q_emb), 3)
    return [metadata[i]["content"] for i in indices[0]]