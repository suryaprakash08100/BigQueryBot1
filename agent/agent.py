import logging
import os
import requests
from typing import Iterable
from dotenv import load_dotenv
load_dotenv()  # ✅ load .env before ADK initializes

# 🔑 Expose Gemini API key to ADK
os.environ.setdefault("GOOGLE_API_KEY", os.getenv("GOOGLE_API_KEY"))

from google.adk.agents import Agent
from google.adk.artifacts.in_memory_artifact_service import InMemoryArtifactService
from google.adk.memory.in_memory_memory_service import InMemoryMemoryService
from google.adk.models.google_llm import Gemini
from google.adk.runners import Runner
from google.adk.sessions.in_memory_session_service import InMemorySessionService
from google.genai import types, errors as genai_errors

from config.config_loader import SETTINGS
from agent.config import MCP_BASE_URL, GEMINI_MODEL, TEMPERATURE, TIMEOUT
from agent.prompts import SQL_GENERATION_PROMPT, RESULT_SUMMARY_PROMPT


# -------------------------------------------------------------------
# Logging
# -------------------------------------------------------------------
logger = logging.getLogger(__name__)
if not logger.handlers:
    logging.basicConfig(level=logging.INFO)


# -------------------------------------------------------------------
# ADK Factories
# -------------------------------------------------------------------
def _create_model() -> Gemini:
    return Gemini(
        model=GEMINI_MODEL,
        temperature=TEMPERATURE,
        timeout=TIMEOUT,
    )


def _create_agent(model: Gemini) -> Agent:
    return Agent(
        name="bigquery_agent",
        model=model,
        instruction="""
You are an internal analytics assistant.

Rules:
- Convert the user question into a valid BigQuery SELECT query
- Use only tables and columns provided in the schema
- Do NOT use INSERT, UPDATE, DELETE, DROP
- Output ONLY SQL, no explanations
""",
    )


def _create_runner(agent: Agent) -> Runner:
    return Runner(
        app_name="bigquery_bot",
        agent=agent,
        session_service=InMemorySessionService(),
        memory_service=InMemoryMemoryService(),
        artifact_service=InMemoryArtifactService(),
    )


# -------------------------------------------------------------------
# MCP helpers
# -------------------------------------------------------------------
def _fetch_schema() -> dict:
    resp = requests.get(f"{MCP_BASE_URL}/schema", timeout=10)
    resp.raise_for_status()
    return resp.json()["schema"]


def _execute_sql(sql: str) -> dict:
    resp = requests.post(
        f"{MCP_BASE_URL}/execute",
        json={"sql": sql},
        timeout=30,
    )
    resp.raise_for_status()
    return resp.json()


# -------------------------------------------------------------------
# ADK helpers (same pattern as senior code)
# -------------------------------------------------------------------
def _content_from_prompt(prompt: str) -> types.Content:
    return types.Content(
        role="user",
        parts=[types.Part(text=prompt)],
    )


def _text_from_event(event) -> str:
    content = getattr(event, "content", None)
    if not content or not getattr(content, "parts", None):
        return ""
    return "".join(
        part.text for part in content.parts if getattr(part, "text", None)
    )


def _collect_agent_text(events: Iterable, agent_name: str) -> str:
    output: list[str] = []
    for event in events:
        if getattr(event, "author", "") == agent_name:
            output.append(_text_from_event(event))
    return "".join(output).strip()


# -------------------------------------------------------------------
# Public service
# -------------------------------------------------------------------
class BigQueryAgentService:
    """
    Production-ready BigQuery NL → SQL agent using Google ADK.
    """

    def __init__(self):
        self.model = _create_model()
        self.agent = _create_agent(self.model)
        self.runner = _create_runner(self.agent)

        # Single reusable session
        self.session = self.runner.session_service.create_session_sync(
            app_name="bigquery_bot",
            user_id="system",
        )

    def handle_query(self, question: str) -> dict:
        logger.info("Processing user query via BigQuery ADK agent")

        # 1️⃣ Fetch schema dynamically
        schema = _fetch_schema()

        # 2️⃣ Generate SQL via ADK agent
        sql_prompt = SQL_GENERATION_PROMPT.format(
            schema=schema,
            question=question,
        )

        try:
            events = self.runner.run(
                user_id=self.session.user_id,
                session_id=self.session.id,
                new_message=_content_from_prompt(sql_prompt),
            )

            sql = _collect_agent_text(events, self.agent.name)
            logger.info("Generated SQL: %s", sql)

            # 3️⃣ Execute SQL via MCP
            execution_result = _execute_sql(sql)

            response = {
                "rows": execution_result["rows"]
            }

            # 4️⃣ Optional: return SQL
            if SETTINGS["agent"]["return_generated_sql"]:
                response["generated_sql"] = sql

            # 5️⃣ Optional: summarize result
            if SETTINGS["agent"]["summarize_result"]:
                summary_prompt = RESULT_SUMMARY_PROMPT.format(
                    result=execution_result["rows"]
                )

                summary_events = self.runner.run(
                    user_id=self.session.user_id,
                    session_id=self.session.id,
                    new_message=_content_from_prompt(summary_prompt),
                )

                response["answer"] = _collect_agent_text(
                    summary_events, self.agent.name
                )

            return response

        except genai_errors.ClientError as e:
            logger.warning("Gemini client/quota error: %s", e)
            return {"error": "LLM quota or client error"}

        except Exception:
            logger.exception("Unexpected error in BigQueryAgentService")
            return {"error": "Internal agent error"}


# -------------------------------------------------------------------
# Backward-compatible function API
# -------------------------------------------------------------------
_service = BigQueryAgentService()


def handle_user_query(question: str) -> dict:
    return _service.handle_query(question)
