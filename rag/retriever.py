
import json
import faiss
import numpy as np

from pathlib import Path
from collections import defaultdict
from sentence_transformers import SentenceTransformer, CrossEncoder


BASE_DIR = Path(__file__).resolve().parent.parent

EMBEDDING_DIR = BASE_DIR / "storage" / "embeddings"
INDEX_FILE = BASE_DIR / "storage" / "faiss_index" / "schema.index"
DOCUMENT_FILE = EMBEDDING_DIR / "document_mapping.json"

MODEL_NAME = "all-MiniLM-L6-v2"
CROSS_ENCODER_NAME = "cross-encoder/ms-marco-MiniLM-L-6-v2"


class SchemaRetriever:

    def __init__(self):

        print("Loading Sentence Transformer model...")
        self.model = SentenceTransformer(MODEL_NAME)

        print("Loading Cross-Encoder model...")
        self.cross_encoder = CrossEncoder(CROSS_ENCODER_NAME)

        print("Loading FAISS index...")
        self.index = faiss.read_index(str(INDEX_FILE))

        print("Loading schema documents...")
        with open(DOCUMENT_FILE, "r", encoding="utf-8") as file:
            self.documents = json.load(file)

        if self.index.ntotal != len(self.documents):
            raise ValueError(
                "FAISS index size does not match document mapping size."
            )

        print("Retriever initialized successfully!")

    def retrieve(self, question):

        # Step 1: Convert question into embedding
        query_embedding = self.model.encode(
            [question],
            convert_to_numpy=True,
            normalize_embeddings=True
        )

        query_embedding = query_embedding.astype("float32")

        # Step 2: Search all schema documents
        total_documents = self.index.ntotal

        scores, indices = self.index.search(
            query_embedding,
            total_documents
        )

        # Step 3: Collect matching documents
        results = []

        for score, index_position in zip(scores[0], indices[0]):

            if index_position == -1:
                continue

            document = self.documents[index_position]

            results.append({
                "id": document["id"],
                "type": document["type"],
                "table": document["table"],
                "column": document["column"],
                "text": document["text"],
                "similarity_score": float(score)
            })

        return results

    def rank_tables(self, retrieved_documents):

        # Group document scores by their parent table
        table_scores = defaultdict(list)

        for document in retrieved_documents:

            table_name = document["table"]

            table_scores[table_name].append(
                document["similarity_score"]
            )

        rankings = []

        for table_name, scores in table_scores.items():

            top_scores = sorted(scores, reverse=True)[:3]

            table_score = float(np.mean(top_scores))

            rankings.append({
                "table": table_name,
                "score": table_score
            })

        rankings.sort(
            key=lambda item: item["score"],
            reverse=True
        )

        return rankings

    def rerank_tables(self, question, retrieved_documents):

        # Step 1: Group schema documents by table
        table_documents = defaultdict(list)

        for document in retrieved_documents:

            table_name = document["table"]

            table_documents[table_name].append(document)

        # Step 2: Prepare one description for each table
        table_descriptions = {}

        for table_name, documents in table_documents.items():

            description_parts = [f"Table: {table_name}"]

            # Add table-level and column-level information
            for document in documents:

                if document["type"] == "table":

                    description_parts.append(document["text"])

                elif document["type"] == "column":

                    description_parts.append(
                        f"Column: {document['column']}. "
                        f"{document['text']}"
                    )

            table_descriptions[table_name] = "\n".join(
                description_parts
            )

        # Step 3: Create question-table pairs
        pairs = []

        table_names = list(table_descriptions.keys())

        for table_name in table_names:

            pairs.append((
                question,
                table_descriptions[table_name]
            ))

        # Step 4: Calculate Cross-Encoder relevance scores
        scores = self.cross_encoder.predict(pairs)

        # Step 5: Create reranked table results
        reranked_results = []

        for table_name, score in zip(table_names, scores):

            reranked_results.append({
                "table": table_name,
                "score": float(score)
            })

        reranked_results.sort(
            key=lambda item: item["score"],
            reverse=True
        )

        return reranked_results
    

    def combine_rankings(
        self,
        faiss_rankings,
        cross_encoder_rankings,
        faiss_weight=0.4,
        cross_encoder_weight=0.6
    ):

        # Step 1: Create lookup dictionaries
        faiss_scores = {
            item["table"]: item["score"]
            for item in faiss_rankings
        }

        cross_encoder_scores = {
            item["table"]: item["score"]
            for item in cross_encoder_rankings
        }

        # Step 2: Min-Max normalization
        def normalize(score_dict):

            values = list(score_dict.values())

            min_score = min(values)
            max_score = max(values)

            if max_score == min_score:
                return {
                    table: 1.0
                    for table in score_dict
                }

            return {
                table: (score - min_score) / (max_score - min_score)
                for table, score in score_dict.items()
            }

        normalized_faiss = normalize(faiss_scores)
        normalized_cross_encoder = normalize(cross_encoder_scores)

        # Step 3: Combine normalized scores
        combined_rankings = []

        for table_name in faiss_scores:

            final_score = (
                faiss_weight * normalized_faiss[table_name]
                +
                cross_encoder_weight * normalized_cross_encoder[table_name]
            )

            combined_rankings.append({

                "table": table_name,

                "faiss_score": faiss_scores[table_name],

                "normalized_faiss_score": normalized_faiss[table_name],

                "cross_encoder_score": cross_encoder_scores[table_name],

                "normalized_cross_encoder_score": normalized_cross_encoder[table_name],

                "final_score": final_score
            })

        # Step 4: Sort by final score
        combined_rankings.sort(
            key=lambda item: item["final_score"],
            reverse=True
        )

        return combined_rankings

    
    def select_candidate_tables(self, combined_rankings):

        if not combined_rankings:
            return []

        # Step 1: Extract final scores
        scores = [
            item["final_score"]
            for item in combined_rankings
        ]

        # Step 2: Calculate the average score
        average_score = float(np.mean(scores))

        # Step 3: Select tables scoring above the average
        candidates = [
            item["table"]
            for item in combined_rankings
            if item["final_score"] >= average_score
        ]

        # Step 4: Fallback if no table is selected
        if not candidates:
            candidates = [combined_rankings[0]["table"]]

        return candidates




if __name__ == "__main__":

    retriever = SchemaRetriever()

    question = "Find all students enrolled in database courses"

    # Stage 1: FAISS retrieval
    results = retriever.retrieve(question)

    print("\nUser Question:", question)
    print("\nTotal Retrieved Documents:", len(results))

    # Stage 2: FAISS-based table ranking
    rankings = retriever.rank_tables(results)

    print("\nFAISS Table Rankings:")

    for item in rankings:

        print(
            item["table"],
            "->",
            round(item["score"], 4)
        )

    # Stage 3: Cross-Encoder reranking
    reranked_results = retriever.rerank_tables(
        question,
        results
    )

    print("\nCross-Encoder Table Rankings:")

    for item in reranked_results:

        print(
            item["table"],
            "->",
            round(item["score"], 4)
        )

    
    # Stage 4: Combine both rankings
    combined_results = retriever.combine_rankings(
        rankings,
        reranked_results
    )

    print("\nCombined Table Rankings:")

    for item in combined_results:

        print("\nTable:", item["table"])
        print("FAISS Score:", round(item["faiss_score"], 4))
        print("Normalized FAISS:", round(item["normalized_faiss_score"], 4))
        print("Cross-Encoder Score:", round(item["cross_encoder_score"], 4))
        print("Normalized Cross-Encoder:", round(item["normalized_cross_encoder_score"], 4))
        print("Final Score:", round(item["final_score"], 4))

    
    # Stage 5: Select candidate tables
    candidate_tables = retriever.select_candidate_tables(
        combined_results
    )

    print("\nSelected Candidate Tables:")

    for table in candidate_tables:
        print(table)


