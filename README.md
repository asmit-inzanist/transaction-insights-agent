# Transaction Insights Agent

An agentic AI system that answers natural language questions over financial transaction data through a Text-to-SQL pipeline, with a rule-based SQL safety layer and statistical anomaly detection — built on LangChain, PostgreSQL, and FastAPI.

## Overview

This project lets you query a large transaction dataset (555K+ rows) using plain English, and automatically flags statistically unusual transactions. It's built with a security-first mindset: the agent connects to the database through a **read-only role**, so it is structurally incapable of modifying or deleting data, regardless of what SQL it generates.

## Features

- **Natural language → SQL agent** — ask questions like *"What is the average transaction amount?"* and get a direct answer, powered by a LangChain SQL agent over PostgreSQL
- **Read-only database access** — the agent connects using a Postgres role with `SELECT`-only permissions, enforced at the database level
- **Anomaly detection** — flags transactions whose amount is statistically unusual (more than N standard deviations above the mean), with a tunable sensitivity threshold
- **SQL validation layer** — a rule-based check that rejects destructive queries (`DROP`, `DELETE`, `UPDATE`, etc.) and queries outside the expected table scope. Currently available as a standalone, tested endpoint (`/validate`); not yet wired into the live agent's execution path — see [Known Limitations](#known-limitations)
- **REST API** — the whole pipeline is exposed via FastAPI, with interactive docs at `/docs`
- **Dockerized** — containerized for consistent, reproducible environments

## Tech Stack

- **FastAPI** — REST API layer
- **LangChain** — Text-to-SQL agent orchestration
- **PostgreSQL** — transaction data store
- **Google Gemini** (`gemini-2.5-flash`) — LLM powering the agent
- **Pandas / NumPy** — data preprocessing and anomaly detection
- **SQLAlchemy** — database-agnostic connection layer
- **Docker** — containerization

## Dataset

Built and tested against the [Fraud Detection dataset](https://www.kaggle.com/datasets/kartik2112/fraud-detection) (Kaggle) — simulated credit card transaction data with a `is_fraud` ground-truth label, used here to validate the anomaly detection heuristic.

## Project Structure

```
transaction-insights-agent/
├── agent/
│   ├── sql_agent.py       # LangChain Text-to-SQL agent setup
│   ├── validator.py       # Rule-based SQL validation logic
│   └── anomaly.py         # Statistical anomaly detection
├── api/
│   └── main.py             # FastAPI app and route definitions
├── db/
│   └── setupdb.py          # Loads CSV data into PostgreSQL
├── data/
│   └── fraudTest.csv       # Source dataset (not committed — see .gitignore)
├── Dockerfile
├── .dockerignore
├── .gitignore
├── requirements.txt
└── README.md
```

## Setup

### 1. Clone and install dependencies
```bash
git clone https://github.com/yourusername/transaction-insights-agent.git
cd transaction-insights-agent
pip install -r requirements.txt
```

### 2. Set up PostgreSQL
Create a local database, then create a restricted, read-only role for the agent to use:
```sql
CREATE DATABASE transactions_db;

CREATE ROLE readonly_agent WITH LOGIN PASSWORD 'yourpassword';
GRANT CONNECT ON DATABASE transactions_db TO readonly_agent;
GRANT USAGE ON SCHEMA public TO readonly_agent;
GRANT SELECT ON transactions TO readonly_agent;
```

### 3. Configure environment variables
Create a `.env` file in the project root:
```
GOOGLE_API_KEY=your_gemini_api_key
DB_USER=readonly_agent
DB_PASSWORD=yourpassword
DB_HOST=localhost
DB_PORT=5432
DB_NAME=transactions_db
```

### 4. Load the dataset
Download the [dataset](https://www.kaggle.com/datasets/kartik2112/fraud-detection) into `data/`, then run:
```bash
python db/setupdb.py
```

### 5. Run the API
```bash
uvicorn api.main:app --reload
```
Visit `http://127.0.0.1:8000/docs` for the interactive API docs.

## Running with Docker

```bash
docker build -t transaction-insights-agent .
docker run -p 8000:8000 --env-file .env transaction-insights-agent
```

**Note:** if PostgreSQL is running on your host machine (not in a container), set `DB_HOST=host.docker.internal` in your `.env` when running via Docker, so the container can reach it.

## API Endpoints

| Endpoint | Method | Description |
|---|---|---|
| `/` | GET | Health check |
| `/query` | POST | Ask a natural language question about the transaction data |
| `/anomalies` | GET | Returns statistically anomalous transactions. Optional `threshold_std` query param (default `3`) tunes sensitivity |
| `/validate` | POST | Standalone check — tests a raw SQL string against the validation ruleset |

### Example request
```bash
curl -X POST http://127.0.0.1:8000/query \
  -H "Content-Type: application/json" \
  -d '{"question": "What is the average transaction amount?"}'
```

## Design Notes

**Why a read-only DB role, separate from validation?**
These protect against different things. The read-only role is a hard, database-enforced guarantee — no query, however generated, can modify data. The validation layer is a softer, scope/correctness check — it catches queries that are technically "safe" reads but outside the intended scope (e.g. targeting an unexpected table). Both layers are useful together; neither replaces the other.

**Why a statistical threshold instead of a trained ML model for anomaly detection?**
It's simple, fast, fully explainable, and requires no labeled training data. Cross-referencing flagged transactions against this dataset's `is_fraud` labels showed that amount alone is a weak fraud signal (flagged outliers clustered in the `travel` category and were mostly not labeled fraud) — a production system would need additional behavioral features, not just transaction size.

## Known Limitations

- **Validation isn't yet wired into the live agent's execution path.** `validate_sql()` is tested and correctly rejects destructive/out-of-scope queries, but currently runs as a standalone check via `/validate`, rather than automatically intercepting SQL generated inside the agent's internal LangChain execution loop. The read-only DB role is what currently protects the live `/query` endpoint.
- **`/query` and `/anomalies` are separate tools**, not a unified multi-tool agent. A natural language request like "find anomalies" sent to `/query` will not reliably reproduce the statistical anomaly logic, since the SQL agent has no awareness of the anomaly detection function. A more complete design would expose anomaly detection as a LangChain `Tool` alongside the SQL tool, letting the agent choose between them.
- **Anomaly detection recomputes from the full table on every request** — no caching. For a larger dataset or production use, this should be cached or run as a scheduled batch job.
- **Column names in `agent/anomaly.py` are currently hardcoded** (`amt`, `trans_num`, etc.) to match this specific dataset. Using a different dataset would require updating these, or refactoring to accept column names as parameters.

## Future Improvements

- Wire `validate_sql()` directly into the agent's SQL execution step
- Combine `/query` and `/anomalies` into a single multi-tool LangChain agent
- Cache anomaly statistics instead of recomputing per request
- Parameterize anomaly detection to work with arbitrary datasets/column names
- Full cloud deployment (Render/Railway) with managed PostgreSQL
