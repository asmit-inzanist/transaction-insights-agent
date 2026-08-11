import pandas as pd
from sqlalchemy import create_engine
import os
from dotenv import load_dotenv
from urllib.parse import quote_plus

load_dotenv()

def get_engine():
    db_user = os.getenv("DB_USER")
    db_password_raw = os.getenv("DB_PASSWORD")
    db_host = os.getenv("DB_HOST")
    db_port = os.getenv("DB_PORT")
    db_name = os.getenv("DB_NAME")

    if not all([db_user, db_password_raw, db_host, db_port, db_name]):
        raise ValueError("Missing one or more required environment variables. Check your .env file.")

    db_password = quote_plus(db_password_raw)
    db_uri = f"postgresql://{db_user}:{db_password}@{db_host}:{db_port}/{db_name}"
    return create_engine(db_uri)

def flag_anomalies(threshold_std: float = 3):
    """
    Flags transactions whose amount is more than `threshold_std` standard
    deviations above the mean transaction amount.
    """
    engine = get_engine()
    df = pd.read_sql("SELECT trans_num, amt, merchant, category, is_fraud FROM transactions", engine)

    mean_amt = df["amt"].mean()
    std_amt = df["amt"].std()
    cutoff = mean_amt + threshold_std * std_amt

    df["is_anomaly"] = df["amt"] > cutoff
    anomalies = df[df["is_anomaly"]].sort_values("amt", ascending=False)

    return {
        "total_transactions": len(df),
        "mean_amount": round(mean_amt, 2),
        "std_amount": round(std_amt, 2),
        "cutoff_used": round(cutoff, 2),
        "anomaly_count": len(anomalies),
        "anomalies": anomalies
    }