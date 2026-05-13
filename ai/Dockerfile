FROM python:3.11-slim
WORKDIR /app
RUN apt-get update && apt-get install -y build-essential cmake libgomp1 && rm -rf /var/lib/apt/lists/*
COPY src/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY src/ ./src/
COPY models/ ./models/
ENV PYTHONUNBUFFERED=1
CMD ["python", "src/activity_worker.py"]
