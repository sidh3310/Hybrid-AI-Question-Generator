import fitz
import os
from PIL import Image
import io
import pickle

def extract_images():
    os.makedirs("static/images", exist_ok=True)
    image_meta = []

    for file in os.listdir("data/textbooks"):
        if file.endswith(".pdf"):
            doc = fitz.open(os.path.join("data/textbooks", file))
            for page_index in range(len(doc)):
                page = doc[page_index]
                images = page.get_images(full=True)

                for img_index, img in enumerate(images):
                    xref = img[0]
                    base = doc.extract_image(xref)
                    image = Image.open(io.BytesIO(base["image"]))

                    if image.width > 200:
                        name = f"{file}_{page_index}_{img_index}.png"
                        path = f"static/images/{name}"
                        image.save(path)

                        image_meta.append({
                            "file": name,
                            "source": file,
                            "page": page_index
                        })

    with open("models/image_metadata.pkl", "wb") as f:
        pickle.dump(image_meta, f)