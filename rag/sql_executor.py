
import sqlite3
from pathlib import Path

from rag.sql_validator import validate_sql


BASE_DIR = Path(__file__).resolve().parent.parent
DATABASE_FILE = BASE_DIR / "database" / "student.db"


def execute_sql(sql_query):

    # Step 1: Validate SQL before execution
    is_valid, validation_result = validate_sql(sql_query)

    if not is_valid:
        raise ValueError(
            f"SQL execution rejected: {validation_result}"
        )

    # Step 2: Check whether the database file exists
    if not DATABASE_FILE.exists():
        raise FileNotFoundError(
            f"Database not found: {DATABASE_FILE}"
        )

    # Step 3: Open SQLite database in read-only mode
    database_uri = DATABASE_FILE.resolve().as_uri() + "?mode=ro"

    connection = sqlite3.connect(
        database_uri,
        uri=True,
        timeout=10
    )

    try:
        # Additional protection against database modifications
        connection.execute("PRAGMA query_only = ON")

        cursor = connection.cursor()

        # Step 4: Execute the validated SQL
        cursor.execute(validation_result)

        # Step 5: Fetch column names and rows
        columns = [
            description[0]
            for description in cursor.description
        ]

        rows = cursor.fetchall()

        return {
            "columns": columns,
            "rows": rows,
            "row_count": len(rows)
        }

    finally:
        connection.close()


if __name__ == "__main__":

    query = """
    SELECT student_name
    FROM STUDENTS
    """

    try:
        result = execute_sql(query)

        print("\nColumns:", result["columns"])
        print("\nResults:")

        for row in result["rows"]:
            print(row)

        print("\nTotal Rows:", result["row_count"])

    except Exception as error:
        print("\nExecution Error:", error)
