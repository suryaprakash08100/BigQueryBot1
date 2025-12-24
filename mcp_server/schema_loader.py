from google.cloud import bigquery
from collections import defaultdict
from dotenv import load_dotenv
import os

# ✅ MUST load env here
load_dotenv()

PROJECT_ID = os.getenv("GCP_PROJECT_ID")
DATASET = os.getenv("BIGQUERY_DATASET")

if not PROJECT_ID or not DATASET:
    raise RuntimeError(
        f"Missing env vars: GCP_PROJECT_ID={PROJECT_ID}, BIGQUERY_DATASET={DATASET}"
    )

def load_schema():
    client = bigquery.Client(project=PROJECT_ID)

    query = f"""
    SELECT table_name, column_name
    FROM `{PROJECT_ID}.{DATASET}.INFORMATION_SCHEMA.COLUMNS`
    ORDER BY table_name
    """

    results = client.query(query).result()

    schema = defaultdict(list)
    for row in results:
        schema[row.table_name].append(row.column_name)

    return dict(schema)
