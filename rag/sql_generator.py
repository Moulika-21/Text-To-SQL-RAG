
import os
import json

from pathlib import Path
from dotenv import load_dotenv
from google import genai
from google.genai import types
from rag.sql_validator import validate_sql

BASE_DIR = Path(__file__).resolve().parent.parent

# Load environment variables from project root
load_dotenv(BASE_DIR / ".env")

# Support either commonly used Gemini API key name
API_KEY = (
    os.getenv("GEMINI_API_KEY")
    or os.getenv("GOOGLE_API_KEY")
)

MODEL_NAME = "gemini-3.5-flash-lite"


class SQLGenerator:

    def __init__(self):

        if not API_KEY:
            raise ValueError(
                "Gemini API key not found. "
                "Check your .env file."
            )

        self.client = genai.Client(api_key=API_KEY)

        print("Gemini client initialized successfully!")

    def generate_sql(self, question, expanded_schema):

        # Extract relevant tables and join conditions
        schema_context = {
            "tables": {},
            "join_conditions": expanded_schema["join_conditions"]
        }

        for table_name, table_info in expanded_schema["tables"].items():

            schema_context["tables"][table_name] = {
                "columns": table_info["columns"],
                "foreign_keys": table_info["foreign_keys"]
            }

        # Convert schema information into JSON
        schema_json = json.dumps(
            schema_context,
            indent=2
        )

        # Construct the prompt
        prompt = f"""
You are an expert Text-to-SQL assistant.

Your task is to convert the user's natural-language question
into a valid SQLite SQL query.

DATABASE SCHEMA:
{schema_json}

USER QUESTION:
{question}

INSTRUCTIONS:

1. Generate SQL using only the tables and columns
   present in the provided schema.

2. Use the provided foreign-key relationships
   and join conditions when joining tables.

3. Generate syntactically valid SQLite SQL.

4. Use appropriate table aliases when necessary.

5. Do not invent table names or column names.

6. Do not generate INSERT, UPDATE, DELETE, DROP,
   ALTER, CREATE, or any other data-modification
   or schema-modification statements.

7. Generate only a SELECT query.

8. If the question cannot be answered using the
   provided schema, return exactly:
   CANNOT_ANSWER

9. Return only the SQL query.
   Do not include Markdown formatting, explanations,
   or code fences.
"""

        print("\nSending reduced schema to Gemini...")

        response = self.client.models.generate_content(
            model=MODEL_NAME,
            contents=prompt,
            config=types.GenerateContentConfig(
                temperature=0.1,
                max_output_tokens=1024
            )
        )

        if not response.text:
            raise RuntimeError(
                "Gemini returned an empty response."
            )

        sql_query = response.text.strip()

        # Remove Markdown fences if the model adds them
        if sql_query.startswith("```"):
            sql_query = sql_query.replace("```sql", "")
            sql_query = sql_query.replace("```", "")
            sql_query = sql_query.strip()

        # Validate the generated SQL
        is_valid, validation_result = validate_sql(sql_query)

        if not is_valid:
            raise ValueError(
                f"Generated SQL failed validation: {validation_result}"
            )

        print("\nSQL validation successful!")

        return validation_result

if __name__ == "__main__":

    from rag.retriever import SchemaRetriever
    from rag.schema_expander import expand_schema

    question = "Find the names of students enrolled in database courses"

    # Step 1: Retrieve relevant schema documents using FAISS
    retriever = SchemaRetriever()

    retrieved_documents = retriever.retrieve(question)

    # Step 2: Rank tables using FAISS scores
    faiss_rankings = retriever.rank_tables(
        retrieved_documents
    )

    # Step 3: Rerank tables using Cross-Encoder
    cross_encoder_rankings = retriever.rerank_tables(
        question,
        retrieved_documents
    )

    # Step 4: Combine both rankings
    combined_rankings = retriever.combine_rankings(
        faiss_rankings,
        cross_encoder_rankings
    )

    # Step 5: Select candidate tables
    candidate_tables = retriever.select_candidate_tables(
        combined_rankings
    )

    print("\nCandidate Tables:")
    print(candidate_tables)

    # Step 6: Expand schema using graph relationships
    expanded_schema = expand_schema(candidate_tables)

    print("\nReduced Schema Tables:")
    print(list(expanded_schema["tables"].keys()))

    print("\nJoin Conditions:")
    for condition in expanded_schema["join_conditions"]:
        print(condition)

    # Step 7: Generate SQL using Gemini
    generator = SQLGenerator()

    sql_query = generator.generate_sql(
        question,
        expanded_schema
    )

    print("\nUser Question:")
    print(question)

    try:
        sql_query = generator.generate_sql(
            question,
            expanded_schema
        )

        print("\nValidated SQL:")
        print(sql_query)

    except ValueError as error:
        print("\nSQL Generation/Validation Error:")
        print(error)
