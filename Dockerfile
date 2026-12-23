# Agenda Generator - Python CLI/GUI
FROM python:3.11-slim

WORKDIR /app

# System deps for PDF generation, GUI (if needed)
RUN apt-get update && apt-get install -y --no-install-recommends \
    tk \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt requirements-dev.txt ./
RUN pip install --no-cache-dir -r requirements.txt -r requirements-dev.txt

COPY . .

# Default: run main.py
CMD ["python", "main.py"]