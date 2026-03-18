FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app

WORKDIR /app

COPY persona_tool/requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir -r /tmp/requirements.txt

COPY bigeye /app/bigeye
COPY src /app/src
COPY tools /app/tools

EXPOSE 8080

CMD ["uvicorn", "src.persona_tool_api:app", "--host", "0.0.0.0", "--port", "8080"]
