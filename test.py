from google.cloud import bigquery

client = bigquery.Client()
result = client.query("SELECT 1").result()

print("BigQuery access OK")
