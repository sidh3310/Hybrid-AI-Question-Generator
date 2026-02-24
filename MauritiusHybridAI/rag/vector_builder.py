import faiss
import numpy as np
import pickle
from sentence_transformers import SentenceTransformer
import open_clip
import torch
from PIL import Image
import os

def build_text_index(chunks):
    model = SentenceTransformer("all-MiniLM-L6-v2")
    embeddings = model.encode(chunks)

    index = faiss.IndexFlatL2(embeddings.shape[1])
    index.add(np.array(embeddings))
    faiss.write_index(index, "models/text_index.faiss")

def build_image_index():
    model, _, preprocess = open_clip.create_model_and_transforms(
        "ViT-B-32", pretrained="openai")
    model.eval()

    embeddings = []
    image_paths = []

    for file in os.listdir("static/images"):
        img = preprocess(Image.open(f"static/images/{file}")).unsqueeze(0)
        with torch.no_grad():
            emb = model.encode_image(img)
        embeddings.append(emb.numpy())
        image_paths.append(file)

    embeddings = np.vstack(embeddings)
    index = faiss.IndexFlatL2(embeddings.shape[1])
    index.add(embeddings)
    faiss.write_index(index, "models/image_index.faiss")

    with open("models/image_paths.pkl", "wb") as f:
        pickle.dump(image_paths, f)