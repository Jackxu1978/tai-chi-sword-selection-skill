FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

WORKDIR /app

COPY . .

RUN useradd --create-home --shell /usr/sbin/nologin mcpuser
USER mcpuser

ENTRYPOINT ["python", "-u", "/app/mcp_server.py"]
