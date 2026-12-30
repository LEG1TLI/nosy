FROM python:3.12-slim

WORKDIR /app
COPY sanitize_text.py /app/sanitize_text.py
USER 65532:65532
ENTRYPOINT ["python3", "-I", "/app/sanitize_text.py"]
