
from pathlib import Path
import json

import networkx as nx

from rag.graph_builder import build_schema_graph
from rag.retriever import SchemaRetriever


BASE_DIR = Path(__file__).resolve().parent.parent
SCHEMA_FILE = BASE_DIR / "metadata" / "schema_metadata.json"


def load_schema():

    with open(SCHEMA_FILE, "r", encoding="utf-8") as file:
        return json.load(file)


def find_shortest_path(graph, start, end):

    try:
        return nx.shortest_path(
            graph,
            source=start,
            target=end
        )

    except (nx.NetworkXNoPath, nx.NodeNotFound):
        return None


def expand_schema(candidate_tables):

    schema = load_schema()

    # Step 1: Build the NetworkX graph
    graph = build_schema_graph()

    # Step 2: Validate candidate tables
    candidate_tables = list(dict.fromkeys(
        table for table in candidate_tables
        if table in schema and table in graph
    ))

    print("\nCandidate Tables:", candidate_tables)

    relevant_tables = set(candidate_tables)
    join_conditions = set()

    if not candidate_tables:
        return {
            "tables": {},
            "join_conditions": []
        }

    # Step 3: Use the highest-ranked table as the anchor
    anchor_table = candidate_tables[0]

    print("\nAnchor Table:", anchor_table)

    # Step 4: Connect every other candidate to the anchor
    for target_table in candidate_tables[1:]:

        path = find_shortest_path(
            graph,
            anchor_table,
            target_table
        )

        if path is None:
            print(f"No path found between {anchor_table} and {target_table}")
            continue

        print(f"\nPath from {anchor_table} to {target_table}:")
        print(" -> ".join(path))

        # Step 5: Include tables and relationships along the path
        for k in range(len(path) - 1):

            current_table = path[k]
            next_table = path[k + 1]

            relevant_tables.add(current_table)
            relevant_tables.add(next_table)

            edge_data = graph.get_edge_data(
                current_table,
                next_table
            )

            if not edge_data:
                continue

            for edge in edge_data.values():

                condition = (
                    f"{edge['from_table']}.{edge['from_column']} = "
                    f"{edge['to_table']}.{edge['to_column']}"
                )

                join_conditions.add(condition)

    # Step 6: Construct the reduced schema
    reduced_schema = {}

    for table_name, table_info in schema.items():

        if table_name in relevant_tables:
            reduced_schema[table_name] = table_info

    return {
        "tables": reduced_schema,
        "join_conditions": sorted(join_conditions)
    }

if __name__ == "__main__":

    # Step 1: Initialize retriever
    retriever = SchemaRetriever()

    question = "Find all students enrolled in database courses"

    # Step 2: FAISS retrieval
    results = retriever.retrieve(question)

    # Step 3: FAISS table ranking
    faiss_rankings = retriever.rank_tables(results)

    # Step 4: Cross-Encoder reranking
    cross_encoder_rankings = retriever.rerank_tables(
        question,
        results
    )

    # Step 5: Combine both rankings
    combined_results = retriever.combine_rankings(
        faiss_rankings,
        cross_encoder_rankings
    )

    # Step 6: Select candidate tables
    candidate_tables = retriever.select_candidate_tables(
        combined_results
    )

    # Step 7: Expand schema using NetworkX
    expanded_schema = expand_schema(candidate_tables)

    print("\n========== FINAL REDUCED SCHEMA ==========")

    for table_name, table_info in expanded_schema["tables"].items():

        print("\nTable:", table_name)

        for column in table_info["columns"]:
            print("  Column:", column["name"])

    print("\n========== JOIN CONDITIONS ==========")

    for condition in expanded_schema["join_conditions"]:
        print(condition)
