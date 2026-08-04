# ─────────────────────────────────────────────────────────
# MediSense AI — Dockerfile (Phase 5)
# Production FastAPI container for clinical decision support
# ─────────────────────────────────────────────────────────
FROM python:3.10-slim

# System dependencies for scikit-learn / shap compilation
RUN apt-get update && \
    apt-get install -y --no-install-recommends gcc g++ && \
    rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Install Python dependencies first (layer caching)
COPY requirements-api.txt .
RUN pip install --no-cache-dir -r requirements-api.txt

# Copy project files
COPY . .

# Expose API port
EXPOSE 8000

# Run with uvicorn
CMD ["uvicorn", "api.main:app", "--host", "0.0.0.0", "--port", "8000"]
