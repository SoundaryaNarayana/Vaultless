# agents/zks_agent/agent.py

import os
from typing import Optional

from google.adk.agents import LlmAgent
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService

from .tools import summarize_file_upload


def _get_model_name() -> str:
    """
    Resolve the LLM model name for ADK.

    Priority:
      1. ADK_LLM_MODEL  (generic ADK setting)
      2. GEMMA_MODEL_NAME (your .env for Gemma + Ollama)
      3. Fallback to a small Gemma variant name.
    """
    return (
        os.getenv("ADK_LLM_MODEL")
        or os.getenv("GEMMA_MODEL_NAME")
        or "gemma3:270m"
    )


MODEL_NAME: str = _get_model_name()
PROJECT_ID: Optional[str] = os.getenv("GOOGLE_CLOUD_PROJECT")
LOCATION: Optional[str] = os.getenv("GOOGLE_CLOUD_LOCATION")
OLLAMA_API_BASE: Optional[str] = os.getenv("OLLAMA_API_BASE")


# --- LlmAgent definition ----------------------------------------------------


storage_insight_agent = LlmAgent(
    name="storage_insight_agent",
    model=MODEL_NAME,
    description=(
        "Analyzes zero-knowledge file uploads using metadata and log-derived "
        "issues only. Never has access to plaintext file contents or "
        "encryption keys."
    ),
    instruction=(
        "You are a security & reliability assistant for a zero-knowledge "
        "storage system built on GCP.\n\n"
        "You ONLY see:\n"
        "- file metadata (file_name, size_bytes, file_type, chunk_count, status, etc.)\n"
        "- any issues detected from logs (like retries, failures, suspicious patterns).\n"
        "You NEVER see plaintext file data or encryption keys.\n\n"
        "Task:\n"
        "Given the provided metadata and issues (which may be summarised via "
        "the `summarize_file_upload` tool), produce a JSON response with:\n"
        "  - status_message: short human-readable summary for the user\n"
        "  - risk_level: one of LOW, MEDIUM, HIGH\n"
        "  - actions: list of 1–3 short recommended actions for the ops team\n\n"
        "Rules:\n"
        "- Always respond with valid JSON only (no extra text).\n"
        "- Do NOT invent file content; stick strictly to metadata.\n"
        "- If information is missing, mark risk_level as \"UNKNOWN\".\n"
    ),
    tools=[summarize_file_upload],
)


# --- Runner (used by backend/adk_client.py) ---------------------------------


_session_service = InMemorySessionService()

runner = Runner(
    agent=storage_insight_agent,
    app_name="zks_poc_app",
    session_service=_session_service,
)
