
import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

METADATA_FILE = BASE_DIR / "metadata" / "generated_metadata.json"

OUTPUT_FILE = BASE_DIR / "metadata" / "schema_documents.json"


def load_metadata():

    with open(METADATA_FILE, "r", encoding="utf-8") as file:
        return json.load(file)


def create_documents():

    metadata = load_metadata()

    documents = []

    for table_name, table_info in metadata.items():

        columns = table_info["columns"]

        # ---------------------------------
        # TABLE DOCUMENT
        # ---------------------------------

        column_names = list(columns.keys())

        table_text = (
            f"Database table: {table_name}. "
            f"Contains the following columns: "
            f"{', '.join(column_names)}."
        )

        documents.append({
            "id": f"{table_name}_TABLE",
            "type": "table",
            "table": table_name,
            "column": None,
            "text": table_text
        })

        # ---------------------------------
        # COLUMN DOCUMENTS
        # ---------------------------------

        for column_name, column_info in columns.items():

            synonym_terms = []

            # Collect WordNet candidate synonyms
            for token, token_info in column_info.get(
                "token_metadata", {}
            ).items():

                for candidate in token_info.get("candidates", []):

                    synonym_terms.append(candidate["word"])

            # Collect structural aliases
            synonym_terms.extend(
                column_info.get("identifier_aliases", [])
            )

            # Remove duplicate terms
            synonym_terms = sorted(
                set(synonym_terms)
            )

            foreign_keys = column_info.get("foreign_keys", [])

            relationship_text = ""

            for fk in foreign_keys:

                relationship_text += (
                    f"References table {fk['referenced_table']} "
                    f"through column {fk['to_column']}. "
                )

            column_text = (
                f"Database table: {table_name}. "
                f"Database column: {column_name}. "
                f"Description: {column_info['description']} "
                f"Data type: {column_info['data_type']}. "
                f"Primary key: {column_info['primary_key']}. "
                f"Alternative terms: {', '.join(synonym_terms)}. "
                f"{relationship_text}"
            )

            documents.append({
                "id": f"{table_name}_{column_name}",
                "type": "column",
                "table": table_name,
                "column": column_name,
                "text": column_text
            })

    return documents


def save_documents(documents):

    OUTPUT_FILE.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    with open(OUTPUT_FILE, "w", encoding="utf-8") as file:

        json.dump(
            documents,
            file,
            indent=4
        )

    print("\nSchema documents saved successfully!")
    print("Location:", OUTPUT_FILE)


if __name__ == "__main__":

    documents = create_documents()

    print("Total documents:", len(documents))

    for document in documents:

        print("\n-----------------------------")
        print("ID:", document["id"])
        print("Type:", document["type"])
        print("Text:", document["text"])

    save_documents(documents)
