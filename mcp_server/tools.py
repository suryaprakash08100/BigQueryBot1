from mcp_server.schema_loader import load_schema
from mcp_server.validators import validate_sql
from mcp_server.bigquery_client import BigQueryClient
from config.config_loader import SETTINGS

bq_client = BigQueryClient()

def get_schema_tool():
    """
    Returns live BigQuery schema.
    """
    return {
        "schema": load_schema()
    }

def execute_query_tool(sql: str):
    """
    Validates and executes a SELECT query based on settings.yaml
    """

    # 1️⃣ Validate SQL (SELECT-only, blocked keywords, datasets)
    validate_sql(sql)

    # 2️⃣ Enforce LIMIT from settings.yaml
    max_rows = SETTINGS["bigquery"]["max_rows"]

    if "limit" not in sql.lower():
        sql = f"{sql} LIMIT {max_rows}"

    # 3️⃣ Execute query
    rows = bq_client.execute(sql)

    return {
        "query": sql,
        "rows": rows
    }
