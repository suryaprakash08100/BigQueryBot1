import os

# MCP server (execution layer)
MCP_BASE_URL = os.getenv("MCP_BASE_URL", "http://localhost:8001")

# Gemini / ADK configuration
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.0-flash-lite")
TEMPERATURE = 0.0
TIMEOUT = 20.0
