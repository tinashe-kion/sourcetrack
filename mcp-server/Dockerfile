FROM python:3.12-slim
WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY server.py test_client.py test_integration.py ./

# host.docker.internal = your Windows machine, where Postgres is on port 5433
ENV DATABASE_URL=postgresql://app:app@host.docker.internal:5433/docint

CMD ["python", "server.py"]
