from fastapi import FastAPI
from pydantic import BaseModel
from agent.agent import handle_user_query
from dotenv import load_dotenv
load_dotenv()

app = FastAPI(title="BigQuery Bot API")

class QueryRequest(BaseModel):
    question: str

@app.post("/ask")
def ask_bot(req: QueryRequest):
    return handle_user_query(req.question)
