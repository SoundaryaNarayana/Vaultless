# backend/app/logging_utils.py
import logging
import google.cloud.logging
from google.cloud.logging_v2.handlers import StructuredLogHandler

LOGGER_NAME = "zks-backend"


def setup_logging():
    logger = logging.getLogger(LOGGER_NAME)

    if logger.handlers:
        return logger

    google_client = google.cloud.logging.Client()
    google_client.setup_logging()  # Send logs to Cloud Logging

    logger.setLevel(logging.INFO)

    structured_handler = StructuredLogHandler()
    logger.addHandler(structured_handler)

    return logger
