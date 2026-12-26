# Text-To-SQL-RAG
# Text-to-SQL RAG Chatbot

An AI-powered Text-to-SQL application that converts natural language questions into SQL queries using **Retrieval-Augmented Generation (RAG)**. The application intelligently retrieves relevant database schema information, generates SQL queries using Google Gemini, executes them against an SQLite database, and displays results through an interactive Streamlit chatbot.

## Overview

Traditional Text-to-SQL applications often send the entire database schema to an LLM for every user query. This can increase token usage, introduce irrelevant context, and reduce SQL generation accuracy.

This project addresses that limitation using a RAG-based approach. Instead of providing the complete schema, the system retrieves only the relevant tables, columns, and relationships required to answer the user's question.

## Key Features

- **Natural Language to SQL:** Converts user questions into SQL queries.
- **Intelligent Schema Retrieval:** Retrieves relevant database tables and columns based on semantic similarity.
- **Semantic Search:** Uses Sentence Transformers and FAISS for efficient schema retrieval.
- **Context-Aware SQL Generation:** Uses Google Gemini to generate SQL based on the retrieved schema.
- **Relationship-Aware Retrieval:** Uses foreign-key relationships and graph traversal to identify the required table joins.
- **SQL Validation:** Uses SQLGlot to validate and inspect generated SQL queries.
- **SQLite Integration:** Executes generated queries against an SQLite database.
- **Interactive Chat Interface:** Provides a conversational interface using Streamlit.

## System Architecture

The application follows a RAG-based pipeline:

1. **User Query:** The user enters a natural language question through the Streamlit chatbot.
2. **Schema Retrieval:** The question is converted into embeddings using Sentence Transformers.
3. **Semantic Search:** FAISS retrieves the most relevant schema information.
4. **Relationship Identification:** Graph-based traversal identifies relationships between relevant tables using foreign keys.
5. **Context Construction:** The retrieved tables, columns, and join conditions are combined into relevant schema context.
6. **SQL Generation:** Google Gemini generates an SQL query using the retrieved context.
7. **SQL Validation:** SQLGlot checks the generated SQL query.
8. **Query Execution:** The validated query is executed against the SQLite database.
9. **Result Display:** The chatbot displays the generated SQL and query results.

## Technologies Used

| Technology | Purpose |
|---|---|
| Python | Core programming language |
| Streamlit | Chatbot user interface |
| Google Gemini | Natural language to SQL generation |
| Sentence Transformers | Text embedding generation |
| FAISS | Vector similarity search |
| NetworkX | Database relationship graph traversal |
| SQLGlot | SQL parsing and validation |
| SQLite | Relational database |
| Python-dotenv | Environment variable management |

## Project Structure

```text
Text-To-SQL-RAG/
│
├── metadata/
│   ├── schema_metadata.json
│   └── generated_metadata.json
│
├── rag/
│   ├── __init__.py
│   ├── schema_retriever.py
│   ├── sql_generator.py
│   ├── sql_executor.py
│   └── ...
│
├── app.py
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```

*Note: Update the project structure to match your actual files.*

## Installation and Setup

### 1. Clone the Repository

```bash
git clone https://github.com/Moulika-21/Text-To-SQL-RAG.git
cd Text-To-SQL-RAG
```

### 2. Create a Virtual Environment

```bash
python -m venv rag_env
```

Activate the environment:

**Windows:**
```bash
rag_env\Scripts\activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure API Key

Create a `.env` file in the project root directory.

```env
GEMINI_API_KEY=your_gemini_api_key
```

Replace the placeholder with your own Gemini API key.

### 5. Run the Application

```bash
streamlit run app.py
```

The application will open in your browser.

## Example Usage

**User Question:**

Find all students enrolled in database courses.

**Generated SQL:**

```sql
SELECT DISTINCT s.student_name
FROM STUDENTS s
JOIN ENROLLMENTS e
    ON s.student_id = e.student_id
JOIN COURSES c
    ON e.course_id = c.course_id
WHERE c.course_name LIKE '%database%';
```

**Expected Output:**

The chatbot displays the matching student names retrieved from the SQLite database.

## Why RAG for Text-to-SQL?

Providing the complete database schema to an LLM for every query is not always efficient, especially when working with databases containing multiple tables.

This project uses RAG to:

- Retrieve only relevant schema information.
- Reduce unnecessary context passed to the LLM.
- Identify relationships between relevant database tables.
- Generate SQL queries with more focused database context.
- Make the system more scalable for larger database schemas.

## Future Enhancements

- Support for multiple database systems such as MySQL and PostgreSQL.
- Improved SQL generation through query feedback and correction.
- Support for complex nested queries and aggregations.
- Enhanced schema retrieval and ranking.
- Query history and conversational memory.

## Author

**Moulika Nandepu**
