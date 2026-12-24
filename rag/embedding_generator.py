
import json
import numpy as np

from pathlib import Path
from sentence_transformers import SentenceTransformer

BASE_DIR = Path(__file__).resolve().parent.parent

DOCUMENT_FILE = BASE_DIR / "metadata" / "schema_documents.json"

OUTPUT_DIR = BASE_DIR / "storage" / "embeddings"

MODEL_NAME = "all-MiniLM-L6-v2"


def generate_embeddings():

    # Load schema documents
    with open(DOCUMENT_FILE, "r", encoding="utf-8") as file:
        documents = json.load(file)

    # Extract document text
    texts = [
        document["text"]
        for document in documents
    ]

    print("Loading Sentence Transformer model...")

    model = SentenceTransformer(MODEL_NAME)

    print("Generating embeddings...")

    embeddings = model.encode(
        texts,
        convert_to_numpy=True,
        normalize_embeddings=True,
        show_progress_bar=True
    )

    # Create storage directory
    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    # Save embeddings
    np.save(
        OUTPUT_DIR / "schema_embeddings.npy",
        embeddings
    )

    # Save mapping between vector positions and documents
    with open(
        OUTPUT_DIR / "document_mapping.json",
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            documents,
            file,
            indent=4
        )

    print("\nEmbedding generation completed!")

    print("Number of documents:", len(documents))

    print("Embedding shape:", embeddings.shape)

    print("Embedding dimension:", embeddings.shape[1])


if __name__ == "__main__":

    generate_embeddings()
