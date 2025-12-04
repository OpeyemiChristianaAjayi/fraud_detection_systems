FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

COPY frontend/requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r /app/requirements.txt

COPY frontend/app.py /app/app.py
COPY data /app/data

EXPOSE 8080
ENV PORT=8080

# BACKEND_URL is set at deployment time
ENV BACKEND_URL="http://localhost:8000"

CMD ["streamlit", "run", "app.py", "--server.port=8080", "--server.address=0.0.0.0"]
