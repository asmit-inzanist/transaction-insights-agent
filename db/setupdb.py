import pandas as pd
from sqlalchemy import create_engine
from urllib.parse import quote_plus

# your actual password, exactly as it is, @ and all
password = quote_plus("asmit@0987")  

engine = create_engine(f"postgresql://postgres:{password}@localhost:5432/transactions_db")

df = pd.read_csv("data/fraudTest.csv")
df.to_sql("transactions", engine, if_exists="replace", index=False)

print(f"Loaded {len(df)} rows into 'transactions' table")