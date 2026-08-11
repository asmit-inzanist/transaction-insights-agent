import os
import pandas as pd
from sqlalchemy import create_engine
from urllib.parse import quote_plus
from dotenv import load_dotenv

load_dotenv()

db_user = os.getenv("DB_ADMIN_USER")
db_password_raw = os.getenv("DB_ADMIN_PASSWORD")
db_host = os.getenv("DB_HOST")
db_port = os.getenv("DB_PORT")
db_name = os.getenv("DB_NAME")

if not all([db_user, db_password_raw, db_host, db_port, db_name]):
    raise ValueError("Missing one or more required environment variables. Check your .env file.")

db_password = quote_plus(db_password_raw)
engine = create_engine(f"postgresql://{db_user}:{db_password}@{db_host}:{db_port}/{db_name}")

df = pd.read_csv("data/fraudTest.csv")
df.to_sql("transactions", engine, if_exists="replace", index=False)

print(f"Loaded {len(df)} rows into 'transactions' table")