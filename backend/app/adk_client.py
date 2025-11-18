# backend/app/adk_client.py
import json
import logging
from typing import Dict, List

from google.genai import types
from agents.zks_agent.agent import runner

from .logging_utils import LOGGER_NAME

logger = logging.getLogger(LOGGER_NAME)

APP_USER_ID = "system"
SESSION_PREFIX = "file_"


async def get_file_insight(file_id: str, file_meta: Dict, issues: List[Dict]):
    """
    Calls ADK agent (Gemini-based) for analysis of metadata/log insights.
    This agent NEVER sees plaintext file content.
    """
    context = (
        f"Generate insight for file_id={file_id}. "
        f"Use metadata and issues only."
    )
    content = types.Content(
        role="user",
        parts=[types.Part(text=context)]
    )

    session_id = f"{SESSION_PREFIX}{file_id}"

    logger.info("adk_invocation", extra={"file_id": file_id})

    final_text = None

    for event in runner.run(
        user_id=APP_USER_ID,
        session_id=session_id,
        new_message=content,
    ):
        if event.is_final_response():
            final_text = event.content.parts[0].text

    if not final_text:
        return {
            "status_message": "No insight generated",
            "risk_level": "UNKNOWN",
            "actions": []
        }

    try:
        insight = json.loads(final_text)
    except Exception:
        insight = {
            "status_message": final_text,
            "risk_level": "UNKNOWN",
            "actions": []
        }

    logger.info(
        "adk_insight",
        extra={"file_id": file_id, "risk_level": insight.get("risk_level")}
    )

    return insight
