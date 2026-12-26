
import streamlit as st
import pandas as pd

from rag.pipeline import TextToSQLPipeline


# ---------------------------------
# PAGE CONFIGURATION
# ---------------------------------

st.set_page_config(
    page_title="Text-to-SQL RAG Assistant",
    page_icon="💬",
    layout="wide"
)


# ---------------------------------
# INITIALIZE PIPELINE
# ---------------------------------

@st.cache_resource
def load_pipeline():

    return TextToSQLPipeline()


# ---------------------------------
# PAGE HEADER
# ---------------------------------

st.title("💬 Text-to-SQL RAG Assistant")

st.write(
    "Ask questions about your database using natural language. "
    "I'll retrieve relevant database information, generate SQL, "
    "and display the results."
)


# ---------------------------------
# LOAD PIPELINE
# ---------------------------------

try:

    with st.spinner("Initializing AI models and database..."):
        pipeline = load_pipeline()

    st.success("Connected successfully!")

except Exception as error:

    st.error(f"Pipeline initialization failed: {error}")
    st.stop()


# ---------------------------------
# CHAT HISTORY
# ---------------------------------

if "messages" not in st.session_state:

    st.session_state.messages = []


# ---------------------------------
# DISPLAY PREVIOUS MESSAGES
# ---------------------------------

for message in st.session_state.messages:

    with st.chat_message(message["role"]):

        st.markdown(message["content"])

        # Display generated SQL if available
        if message.get("sql"):

            with st.expander("View Generated SQL"):

                st.code(
                    message["sql"],
                    language="sql"
                )

        # Display query results if available
        if message.get("columns") is not None:

            if message["columns"]:

                dataframe = pd.DataFrame(
                    message["rows"],
                    columns=message["columns"]
                )

                st.dataframe(
                    dataframe,
                    use_container_width=True
                )

                st.caption(
                    f"Total rows returned: {message['row_count']}"
                )


# ---------------------------------
# USER INPUT
# ---------------------------------

user_question = st.chat_input(
    "Ask a question about your database..."
)


# ---------------------------------
# PROCESS USER QUESTION
# ---------------------------------

if user_question:

    # Display user question
    with st.chat_message("user"):

        st.markdown(user_question)

    # Save user question
    st.session_state.messages.append({
        "role": "user",
        "content": user_question
    })

    # Generate response
    with st.chat_message("assistant"):

        with st.spinner("Analyzing your question and generating SQL..."):

            try:

                result = pipeline.run(user_question)

                # Handle questions that cannot be answered
                if result["sql"] is None:

                    assistant_message = result["message"]

                    st.warning(assistant_message)

                    st.session_state.messages.append({
                        "role": "assistant",
                        "content": assistant_message,
                        "sql": None,
                        "columns": [],
                        "rows": [],
                        "row_count": 0
                    })

                else:

                    st.success("Query executed successfully!")

                    st.markdown("**Generated SQL:**")

                    st.code(
                        result["sql"],
                        language="sql"
                    )

                    st.markdown("**Query Results:**")

                    dataframe = pd.DataFrame(
                        result["rows"],
                        columns=result["columns"]
                    )

                    st.dataframe(
                        dataframe,
                        use_container_width=True
                    )

                    st.caption(
                        f"Total rows returned: {result['row_count']}"
                    )

                    assistant_message = (
                        f"I found {result['row_count']} matching records."
                    )

                    st.session_state.messages.append({
                        "role": "assistant",
                        "content": assistant_message,
                        "sql": result["sql"],
                        "columns": result["columns"],
                        "rows": result["rows"],
                        "row_count": result["row_count"]
                    })

                        
            except Exception as error:

                error_details = str(error)

                # Handle prohibited SQL operations
                if "Only SELECT queries are allowed" in error_details:

                    assistant_message = (
                        "I can only answer questions that retrieve information "
                        "from the database. Only SELECT queries are allowed. "
                        "Operations such as DELETE, UPDATE, INSERT, and DROP "
                        "are not supported."
                    )

                    st.warning(assistant_message)

                else:

                    assistant_message = (
                        f"Sorry, something went wrong: {error_details}"
                    )

                    st.error(assistant_message)

                # Save the assistant response in chat history
                st.session_state.messages.append({
                    "role": "assistant",
                    "content": assistant_message,
                    "sql": None,
                    "columns": None,
                    "rows": None,
                    "row_count": 0
                })

