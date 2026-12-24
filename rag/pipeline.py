
from rag.retriever import SchemaRetriever
from rag.schema_expander import expand_schema
from rag.sql_generator import SQLGenerator
from rag.sql_executor import execute_sql


class TextToSQLPipeline:

    def __init__(self):

        print("\nInitializing Text-to-SQL pipeline...")

        # Initialize the retriever
        self.retriever = SchemaRetriever()

        # Initialize Gemini SQL generator
        self.generator = SQLGenerator()

        print("\nPipeline initialized successfully!")

    def run(self, question):

        print("\n========== USER QUESTION ==========")
        print(question)

        # Step 1: Retrieve relevant schema documents
        retrieved_documents = self.retriever.retrieve(question)

        # Step 2: Rank tables using FAISS
        faiss_rankings = self.retriever.rank_tables(
            retrieved_documents
        )

        # Step 3: Rerank tables using Cross-Encoder
        cross_encoder_rankings = self.retriever.rerank_tables(
            question,
            retrieved_documents
        )

        # Step 4: Combine both rankings
        combined_rankings = self.retriever.combine_rankings(
            faiss_rankings,
            cross_encoder_rankings
        )

        # Step 5: Select candidate tables
        candidate_tables = self.retriever.select_candidate_tables(
            combined_rankings
        )

        print("\nSelected Candidate Tables:")
        print(candidate_tables)

        # Step 6: Expand schema using NetworkX
        expanded_schema = expand_schema(candidate_tables)

        if not expanded_schema["tables"]:
            raise ValueError(
                "No relevant database tables were found."
            )

        # Step 7: Generate SQL using Gemini
        sql_query = self.generator.generate_sql(
            question,
            expanded_schema
        )

        if sql_query.strip() == "CANNOT_ANSWER":
            return {
                "sql": None,
                "columns": [],
                "rows": [],
                "row_count": 0,
                "message": "The question cannot be answered using this database."
            }

        # Step 8: Execute validated SQL safely
        results = execute_sql(sql_query)

        return {
            "sql": sql_query,
            "columns": results["columns"],
            "rows": results["rows"],
            "row_count": results["row_count"],
            "message": "Query executed successfully."
        }


if __name__ == "__main__":

    pipeline = TextToSQLPipeline()

    question = "Find the names of students enrolled in database courses"

    try:

        result = pipeline.run(question)

        print("\n========== GENERATED SQL ==========")
        print(result["sql"])

        print("\n========== QUERY RESULTS ==========")

        print("Columns:", result["columns"])

        for row in result["rows"]:
            print(row)

        print("\nTotal Rows:", result["row_count"])

    except Exception as error:

        print("\nPipeline Error:", error)
