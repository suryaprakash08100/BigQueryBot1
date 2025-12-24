from google.cloud import bigquery
from dotenv import load_dotenv
import os

load_dotenv()  # ✅ MUST be here

class BigQueryClient:
    def __init__(self):
        self.client = bigquery.Client(
            project=os.getenv("GCP_PROJECT_ID")
        )

    def execute(self, sql: str):
        query_job = self.client.query(sql)
        results = query_job.result()
        return [dict(row) for row in results]
