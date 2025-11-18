# frontend/Dockerfile

FROM python:3.11-slim

# Disable .pyc and enable unbuffered output
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

# Set working directory inside container
WORKDIR /app

# System dependencies (minimal)
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Copy frontend source code
COPY frontend/ ./frontend/

# Install Python dependencies
RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir -r frontend/requirements.txt

# Streamlit runs by default on port 8501 — change to 8080 for Cloud Run
EXPOSE 8080

# Run the frontend Streamlit app
CMD ["streamlit", "run", "frontend/streamlit_app.py", "--server.port=8080", "--server.address=0.0.0.0"]
