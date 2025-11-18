# agents/zks_agent/tools.py

from typing import Dict, List


def summarize_file_upload(file_meta: Dict, issues: List[Dict]) -> Dict:
    """
    Tool: Summarise a zero-knowledge file upload using only metadata + issues.

    ADK will treat this function as a tool the LLM can call.
    It NEVER receives plaintext file contents, only:
      - file_meta: Firestore-style metadata (file_name, size_bytes, status, etc.)
      - issues: list of dictionaries describing any anomalies or warnings
        (e.g., {"type": "MERKLE_MISMATCH", "details": "..."}).

    Returns a compact, structured summary that the LLM can embed
    into its final JSON response.
    """
    size_bytes = file_meta.get("size_bytes", 0)
    size_mb = round(size_bytes / (1024 * 1024), 2) if size_bytes else 0.0

    summary = {
        "file_id": file_meta.get("file_id"),
        "file_name": file_meta.get("file_name"),
        "file_type": file_meta.get("file_type"),
        "size_mb": size_mb,
        "chunk_count": file_meta.get("chunk_count"),
        "status": file_meta.get("status"),
        "issues_detected": issues or [],
    }
    return summary
