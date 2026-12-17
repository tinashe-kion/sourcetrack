# Build from the project root, because the MCP server reuses the backend code:
#   docker build -f mcp-server/Dockerfile -t sourcetrack-mcp .
FROM python:3.12-slim
WORKDIR /app

COPY backend ./backend
COPY mcp-server ./mcp-server
RUN pip install --no-cache-dir "mcp>=1.2,<2" -r backend/requirements.txt

ENV DATABASE_URL=postgresql://sourcetrack:sourcetrack@host.docker.internal:5432/sourcetrack
CMD ["python", "mcp-server/server.py", "--transport", "sse", "--host", "0.0.0.0"]
