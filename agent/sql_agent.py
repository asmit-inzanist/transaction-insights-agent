import os
from dotenv import load_dotenv
from urllib.parse import quote_plus
from langchain_community.utilities import SQLDatabase
from langchain_community.agent_toolkits import create_sql_agent
from langchain_google_genai import ChatGoogleGenerativeAI
from agent.validator import validate_sql

load_dotenv()

# build the connection string using the READ-ONLY role, not postgres superuser
db_user = os.getenv("DB_USER")
db_password = quote_plus(os.getenv("DB_PASSWORD"))
db_host = os.getenv("DB_HOST")
db_port = os.getenv("DB_PORT")
db_name = os.getenv("DB_NAME")

db_uri = f"postgresql://{db_user}:{db_password}@{db_host}:{db_port}/{db_name}"
db = SQLDatabase.from_uri(db_uri)

llm = ChatGoogleGenerativeAI(
    model="gemini-2.5-flash",
    google_api_key=os.getenv("GOOGLE_API_KEY")
)

agent = create_sql_agent(
    llm=llm,
    db=db,
    verbose=True,
    agent_type="tool-calling",
    return_intermediate_steps=True
)

def run_validated_query(question: str):
    result = agent.invoke({"input": question})

    # pull out the SQL query the agent actually ran, from intermediate steps
    executed_sql = None
    for step in result.get("intermediate_steps", []):
        action = step[0]
        if hasattr(action, "tool") and "query" in action.tool.lower():
            executed_sql = action.tool_input.get("query") if isinstance(action.tool_input, dict) else action.tool_input

    if executed_sql:
        is_valid, reason = validate_sql(executed_sql)
        if not is_valid:
            return {"answer": None, "error": reason, "sql": executed_sql}

    output = result["output"]
    if isinstance(output, list):
        answer = output[0]["text"]
    else:
        answer = output

    return {"answer": answer, "sql": executed_sql, "validation": "passed"}