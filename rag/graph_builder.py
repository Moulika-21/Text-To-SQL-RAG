
import json
import networkx as nx

from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent.parent

SCHEMA_FILE = BASE_DIR / "metadata" / "schema_metadata.json"


def load_schema():

    with open(SCHEMA_FILE, "r", encoding="utf-8") as file:
        return json.load(file)


def build_schema_graph():

    schema = load_schema()

    # MultiGraph supports multiple FK relationships
    # between the same pair of tables.
    graph = nx.MultiGraph()

    # Step 1: Add all database tables as nodes
    for table_name, table_info in schema.items():

        graph.add_node(
            table_name,
            columns=[
                column["name"]
                for column in table_info["columns"]
            ]
        )

    # Step 2: Add foreign-key relationships as edges
    for table_name, table_info in schema.items():

        for fk in table_info["foreign_keys"]:

            referenced_table = fk["referenced_table"]

            graph.add_edge(
                table_name,
                referenced_table,
                from_table=table_name,
                from_column=fk["from_column"],
                to_table=referenced_table,
                to_column=fk["to_column"]
            )

    return graph


def display_graph(graph):

    print("\n========== DATABASE GRAPH ==========")

    print("\nTotal tables (nodes):", graph.number_of_nodes())

    print("Total relationships (edges):", graph.number_of_edges())

    print("\nTABLES:")

    for table_name, details in graph.nodes(data=True):

        print("\nTable:", table_name)
        print("Columns:", details["columns"])

    print("\nFOREIGN KEY RELATIONSHIPS:")

    for from_table, to_table, edge_data in graph.edges(data=True):

        print(
            f"{edge_data['from_table']}."
            f"{edge_data['from_column']} "
            f"--> "
            f"{edge_data['to_table']}."
            f"{edge_data['to_column']}"
        )


if __name__ == "__main__":

    graph = build_schema_graph()

    display_graph(graph)
