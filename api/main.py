from fastapi import FastAPI
from pydantic import BaseModel
from agent.sql_agent import agent
from agent.anomaly import flag_anomalies
from agent.validator import validate_sql

app = FastAPI(title="Transaction Insights Agent")


class Query(BaseModel):
    question: str


class SQLCheck(BaseModel):
    sql: str


@app.get("/")
def root():
    return {"message": "Transaction Insights Agent is running"}


@app.post("/query")
def query_transactions(query: Query):
    result = agent.invoke({"input": query.question})

    output = result["output"]
    if isinstance(output, list):
        answer = output[0]["text"]
    else:
        answer = output

    return {"question": query.question, "answer": answer}


@app.post("/validate")
def validate_query(check: SQLCheck):
    """
    Standalone validation check — demonstrates the SQL safety layer.
    Not yet wired into the live agent's execution path (see README/notes).
    """
    is_valid, reason = validate_sql(check.sql)
    return {"sql": check.sql, "is_valid": is_valid, "reason": reason}


@app.get("/anomalies")
def get_anomalies(threshold_std: float = 3):
    result = flag_anomalies(threshold_std)
    top_anomalies = result["anomalies"].head(20).to_dict(orient="records")

    return {
        "total_transactions": result["total_transactions"],
        "mean_amount": result["mean_amount"],
        "std_amount": result["std_amount"],
        "cutoff_used": result["cutoff_used"],
        "anomaly_count": result["anomaly_count"],
        "top_anomalies": top_anomalies
    }