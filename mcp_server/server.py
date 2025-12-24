from fastapi import FastAPI, HTTPException
from mcp_server.tools import get_schema_tool, execute_query_tool
from dotenv import load_dotenv
load_dotenv()
app = FastAPI(title="MCP BigQuery Server")

@app.get("/health")
def health_check():
    return {"status": "ok"}

@app.get("/schema")
def get_schema():
    return get_schema_tool()

@app.post("/execute")
def execute_query(payload: dict):
    sql = payload.get("sql")
    if not sql:
        raise HTTPException(status_code=400, detail="SQL query is required")

    try:
        return execute_query_tool(sql)
    except ValueError as e:
        # 🔑 Convert validation error to HTTP response
        raise HTTPException(status_code=400, detail=str(e))