import sqlite3
import json
from pathlib import Path

from config import DB_PATH

def get_table_names(cursor):

    cursor.execute("""
        SELECT name
        FROM sqlite_master
        WHERE type = 'table'
        AND name NOT LIKE 'sqlite_%'
        ORDER BY name;
    """)

    tables = cursor.fetchall()

    return [table[0] for table in tables]

def get_columns(cursor, table_name):

    cursor.execute(
        f'PRAGMA table_info("{table_name}")'
    )

    columns = cursor.fetchall()

    column_details = []

    for column in columns:

        column_details.append({

            "name": column[1],

            "type": column[2],

            "not_null": bool(column[3]),

            "default_value": column[4],

            "primary_key": bool(column[5])

        })

    return column_details

def get_foreign_keys(cursor, table_name):

    cursor.execute(
        f'PRAGMA foreign_key_list("{table_name}")'
    )

    foreign_keys = cursor.fetchall()

    relationships = []

    for fk in foreign_keys:

        relationships.append({

            "referenced_table": fk[2],

            "from_column": fk[3],

            "to_column": fk[4]

        })

    return relationships

def extract_schema():

    connection = sqlite3.connect(str(DB_PATH))

    cursor = connection.cursor()

    try:

        table_names = get_table_names(cursor)

        schema = {}

        for table_name in table_names:

            schema[table_name] = {

                "columns": get_columns(
                    cursor, table_name
                ),

                "foreign_keys": get_foreign_keys(
                    cursor, table_name
                )

            }

        return schema

    finally:

        connection.close()

def save_schema(schema):

    metadata_dir = Path(__file__).resolve().parent.parent / "metadata"

    metadata_dir.mkdir(exist_ok=True)

    output_file = metadata_dir / "schema_metadata.json"

    with open(output_file, "w", encoding="utf-8") as file:

        json.dump(
            schema,
            file,
            indent=4
        )

    print("Schema metadata saved successfully!")
    print("Location:", output_file)

if __name__ == "__main__":

    schema = extract_schema()

    print(json.dumps(schema, indent=4))

    save_schema(schema)
    