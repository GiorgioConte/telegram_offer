FROM python:3.12-slim

WORKDIR /app

COPY app.py dedupe.py storage.py README.md /app/

RUN mkdir -p /app/data

EXPOSE 8080

CMD ["python3", "/app/app.py"]
