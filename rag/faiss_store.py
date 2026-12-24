import json
import numpy as np
import faiss

from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

EMBEDDING_DIR = BASE_DIR / "storage" / "embeddings"

EMBEDDING_FILE = EMBEDDING_DIR / "schema_embeddings.npy"

DOCUMENT_FILE = EMBEDDING_DIR / "document_mapping.json"

INDEX_DIR = BASE_DIR / "storage" / "faiss_index"

INDEX_FILE = INDEX_DIR / "schema.index"


def create_faiss_index():

    # Load embeddings
    embeddings = np.load(EMBEDDING_FILE)

    # FAISS requires float32 vectors
    embeddings = embeddings.astype("float32")

    # Get embedding dimension
    dimension = embeddings.shape[1]

    # Create FAISS index
    index = faiss.IndexFlatIP(dimension)

    # Add embeddings to index
    index.add(embeddings)

    # Create directory
    INDEX_DIR.mkdir(parents=True, exist_ok=True)

    # Save index
    faiss.write_index(index, str(INDEX_FILE))

    print("FAISS index created successfully!")
    print("Number of vectors:", index.ntotal)
    print("Embedding dimension:", dimension)
    print("Index location:", INDEX_FILE)


if __name__ == "__main__":
    create_faiss_index()