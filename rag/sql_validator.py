
import sqlglot
from sqlglot import exp


def validate_sql(sql_query):

    if not sql_query or not sql_query.strip():
        return False, "SQL query is empty."

    try:
        # Parse the SQL query using SQLite dialect
        parsed_queries = sqlglot.parse(
            sql_query,
            read="sqlite"
        )

        # Reject multiple SQL statements
        if len(parsed_queries) != 1:
            return False, "Only one SQL statement is allowed."

        parsed_query = parsed_queries[0]

        if parsed_query is None:
            return False, "Invalid SQL query."

        # Allow only SELECT statements
        if not isinstance(parsed_query, exp.Query):
            return False, "Only SELECT queries are allowed."

        # Reject SELECT INTO, which can create a table
        if parsed_query.find(exp.Into):
            return False, "SELECT INTO is not allowed."

        return True, parsed_query.sql(dialect="sqlite")

    except sqlglot.errors.ParseError:
        return False, "Invalid SQL syntax."


if __name__ == "__main__":

    test_queries = [
        "SELECT student_name FROM STUDENTS",

        "DELETE FROM STUDENTS",

        "UPDATE STUDENTS SET student_name = 'John'",

        "SELECT * FROM STUDENTS; DROP TABLE STUDENTS",

        "SELECT * FORM STUDENTS"
    ]

    for query in test_queries:

        is_valid, result = validate_sql(query)

        print("\nQuery:", query)
        print("Valid:", is_valid)
        print("Result:", result)
