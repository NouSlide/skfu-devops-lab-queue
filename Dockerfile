FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app
COPY requirements.txt .
RUN python -m pip install --no-cache-dir --disable-pip-version-check -r requirements.txt
RUN adduser --system --uid 10001 --group app

COPY service ./service
USER app
EXPOSE 8000

CMD ["python", "-m", "uvicorn", "service.api:app", "--host", "0.0.0.0", "--port", "8000"]
