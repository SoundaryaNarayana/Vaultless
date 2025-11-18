# backend/Dockerfile

FROM python:3.11-slim

# Prevent Python from writing .pyc files and buffering stdout/stderr
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

# Set working directory
WORKDIR /app

# System deps (if you need them later, keep minimal for now)
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Copy backend code
COPY backend/ ./backend/
# Copy agents so adk_client.py can import agents.zks_agent.agent
COPY agents/ ./agents/

# Install Python dependencies
RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir -r backend/requirements.txt

# Expose port for Cloud Run / local dev
EXPOSE 8080

# Default command: run FastAPI app with Uvicorn
# Note: app.main:app → backend/app/main.py -> app = FastAPI(...)
CMD ["uvicorn", "backend.app.main:app", "--host", "0.0.0.0", "--port", "8080"]
