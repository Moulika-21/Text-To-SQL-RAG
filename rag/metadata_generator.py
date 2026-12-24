
import json
import re
from pathlib import Path

import nltk
import numpy as np

from nltk.corpus import wordnet
from sentence_transformers import SentenceTransformer


# --------------------------------------------------
# PATH CONFIGURATION
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent.parent

SCHEMA_FILE = BASE_DIR / "metadata" / "schema_metadata.json"

OUTPUT_FILE = BASE_DIR / "metadata" / "generated_metadata.json"

MODEL_NAME = "all-MiniLM-L6-v2"

# Initial experimental threshold. We will tune this
# using actual retrieval tests.
SYNONYM_THRESHOLD = 0.35

MAX_SYNONYMS_PER_WORD = 5


# --------------------------------------------------
# LOAD MODEL AND SCHEMA
# --------------------------------------------------

def load_schema():

    with open(SCHEMA_FILE, "r", encoding="utf-8") as file:
        return json.load(file)


def load_model():

    print("Loading Sentence Transformer model...")

    return SentenceTransformer(MODEL_NAME)


# --------------------------------------------------
# IDENTIFIER TOKENIZATION
# --------------------------------------------------

def tokenize_identifier(identifier):

    # HTTPServer -> HTTP Server
    identifier = re.sub(
        r"([A-Z]+)([A-Z][a-z])",
        r"\1 \2",
        identifier
    )

    # studentName -> student Name
    identifier = re.sub(
        r"([a-z0-9])([A-Z])",
        r"\1 \2",
        identifier
    )

    # Split underscores and other separators
    tokens = re.split(r"[^a-zA-Z0-9]+", identifier)

    return [
        token.lower()
        for token in tokens
        if token
    ]


# --------------------------------------------------
# CREATE CONTEXT FROM DATABASE SCHEMA
# --------------------------------------------------

def create_column_context(
    table_name,
    column_name,
    column_info,
    table_info
):

    columns = [
        column["name"]
        for column in table_info["columns"]
    ]

    foreign_keys = table_info.get("foreign_keys", [])

    context = (
        f"Database table: {table_name}. "
        f"Available columns: {', '.join(columns)}. "
        f"Column being analyzed: {column_name}. "
        f"Data type: {column_info['type']}. "
    )

    if column_info["primary_key"]:
        context += "This column is a primary key. "

    for fk in foreign_keys:

        if fk["from_column"] == column_name:

            context += (
                f"This column references "
                f"{fk['referenced_table']}."
                f"{fk['to_column']}. "
            )

    return context


# --------------------------------------------------
# WORDNET SYNSET RETRIEVAL
# --------------------------------------------------

def get_synsets(word):

    if len(word) < 3:
        return []

    # Consider multiple grammatical categories.
    positions = [
        wordnet.NOUN,
        wordnet.VERB,
        wordnet.ADJ,
        wordnet.ADV
    ]

    synsets = []

    for pos in positions:
        synsets.extend(
            wordnet.synsets(word, pos=pos)
        )

    # Remove duplicate synsets while preserving order.
    return list(dict.fromkeys(synsets))


# --------------------------------------------------
# WORD SENSE DISAMBIGUATION
# --------------------------------------------------

def select_best_sense(
    model,
    word,
    context
):

    synsets = get_synsets(word)

    if not synsets:
        return None

    # Build a description for every possible meaning.
    sense_descriptions = []

    for synset in synsets:

        examples = " ".join(synset.examples())

        description = (
            f"Word: {word}. "
            f"Meaning: {synset.definition()}. "
            f"Examples: {examples}."
        )

        sense_descriptions.append(description)

    # Encode the database context and possible meanings.
    texts = [context] + sense_descriptions

    embeddings = model.encode(
        texts,
        convert_to_numpy=True,
        normalize_embeddings=True
    )

    context_embedding = embeddings[0]

    sense_embeddings = embeddings[1:]

    scores = np.dot(
        sense_embeddings,
        context_embedding
    )

    best_index = int(np.argmax(scores))

    best_synset = synsets[best_index]

    return {
        "synset": best_synset,
        "definition": best_synset.definition(),
        "similarity": round(
            float(scores[best_index]), 4
        )
    }


# --------------------------------------------------
# CONTEXTUAL SYNONYM FILTERING
# --------------------------------------------------

def generate_synonyms(
    model,
    word,
    context
):

    selected_sense = select_best_sense(
        model,
        word,
        context
    )

    if selected_sense is None:
        return {
            "selected_meaning": None,
            "candidates": [],
            "sense_score": None
        }

    synset = selected_sense["synset"]

    definition = selected_sense["definition"]

    # Only use synonyms belonging to the selected sense.
    candidates = set()

    for lemma in synset.lemmas():

        candidate = lemma.name().replace("_", " ").lower()

        if candidate != word.lower():
            candidates.add(candidate)

    if not candidates:
        return {
            "selected_meaning": definition,
            "candidates": [],
            "sense_score": selected_sense["similarity"]
        }

    candidates = sorted(candidates)

    # Compare candidates against the selected meaning.
    candidate_texts = [
        f"The word {candidate} means {definition}"
        for candidate in candidates
    ]

    reference_text = f"The word {word} means {definition}"

    texts = [reference_text] + candidate_texts

    embeddings = model.encode(
        texts,
        convert_to_numpy=True,
        normalize_embeddings=True
    )

    reference_embedding = embeddings[0]

    candidate_embeddings = embeddings[1:]

    scores = np.dot(
        candidate_embeddings,
        reference_embedding
    )

    ranked = sorted(
        zip(candidates, scores),
        key=lambda item: item[1],
        reverse=True
    )

    accepted = []

    for candidate, score in ranked:

        if score >= SYNONYM_THRESHOLD:

            accepted.append({
                "word": candidate,
                "similarity": round(float(score), 4)
            })

        if len(accepted) >= MAX_SYNONYMS_PER_WORD:
            break

    return {
        "selected_meaning": definition,
        "candidates": accepted,
        "sense_score": selected_sense["similarity"]
    }


# --------------------------------------------------
# STRUCTURAL COLUMN INTERPRETATION
# --------------------------------------------------

def generate_description(
    table_name,
    column_name,
    column_info,
    table_info
):

    foreign_keys = table_info.get("foreign_keys", [])

    # Foreign-key meaning comes from the actual relationship.
    for fk in foreign_keys:

        if fk["from_column"] == column_name:

            return (
                f"Reference to the {fk['to_column']} column "
                f"in the {fk['referenced_table']} table."
            )

    # Primary-key meaning comes from the declared constraint.
    if column_info["primary_key"]:

        tokens = tokenize_identifier(column_name)

        entity_tokens = [
            token for token in tokens
            if token != "id"
        ]

        if entity_tokens:

            entity = " ".join(entity_tokens)

            return (
                f"Unique identifier assigned to each "
                f"{entity} record."
            )

        return (
            f"Unique identifier for records in the "
            f"{table_name} table."
        )

    # For columns without explicit semantic evidence,
    # do not invent a business definition.
    return (
        f"Column storing the value represented by "
        f"{column_name} in the {table_name} table."
    )


# --------------------------------------------------
# STRUCTURAL ALTERNATIVE TERMS
# --------------------------------------------------

def generate_identifier_aliases(
    column_name,
    column_info
):

    tokens = tokenize_identifier(column_name)

    aliases = []

    # Generate aliases only when the schema establishes
    # that this column is an identifier.
    if column_info["primary_key"]:

        entity_tokens = [
            token for token in tokens
            if token != "id"
        ]

        if entity_tokens:

            entity = " ".join(entity_tokens)

            aliases.extend([
                f"{entity} identifier",
                f"{entity} number"
            ])

    return list(dict.fromkeys(aliases))


# --------------------------------------------------
# PROCESS INDIVIDUAL COLUMN
# --------------------------------------------------

def process_column(
    model,
    table_name,
    column,
    table_info
):

    column_name = column["name"]

    tokens = tokenize_identifier(column_name)

    context = create_column_context(
        table_name,
        column_name,
        column,
        table_info
    )

    token_metadata = {}

    # Generate contextual synonyms for each recognized word.
    for token in tokens:

        result = generate_synonyms(
            model,
            token,
            context
        )

        token_metadata[token] = result

    description = generate_description(
        table_name,
        column_name,
        column,
        table_info
    )

    identifier_aliases = generate_identifier_aliases(
        column_name,
        column
    )

    return {
        "original_name": column_name,
        "data_type": column["type"],
        "primary_key": column["primary_key"],
        "foreign_keys": [
            fk for fk in table_info.get("foreign_keys", [])
            if fk["from_column"] == column_name
        ],
        "tokens": tokens,
        "description": description,
        "token_metadata": token_metadata,
        "identifier_aliases": identifier_aliases
    }


# --------------------------------------------------
# GENERATE METADATA FOR ENTIRE DATABASE
# --------------------------------------------------

def generate_metadata():

    schema = load_schema()

    model = load_model()

    generated_metadata = {}

    for table_name, table_info in schema.items():

        print(f"\nProcessing table: {table_name}")

        generated_metadata[table_name] = {
            "columns": {}
        }

        for column in table_info["columns"]:

            column_name = column["name"]

            print(f"  Processing column: {column_name}")

            metadata = process_column(
                model,
                table_name,
                column,
                table_info
            )

            generated_metadata[table_name]["columns"][
                column_name
            ] = metadata

    OUTPUT_FILE.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    with open(OUTPUT_FILE, "w", encoding="utf-8") as file:

        json.dump(
            generated_metadata,
            file,
            indent=4
        )

    print("\nMetadata generation completed!")
    print("Output:", OUTPUT_FILE)


# --------------------------------------------------
# MAIN
# --------------------------------------------------

if __name__ == "__main__":

    try:
        wordnet.ensure_loaded()

    except LookupError:

        print("WordNet dataset is missing.")

        nltk.download("wordnet")

        wordnet.ensure_loaded()

    generate_metadata()
