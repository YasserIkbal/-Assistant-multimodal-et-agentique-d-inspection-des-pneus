FROM python:3.12-slim
WORKDIR /app
RUN useradd -m app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
ENV PYTHONPATH=/app/src PNEUDOC_HOME=/app
USER app
EXPOSE 8080 8501
CMD ["python", "-m", "pneudoc.cli", "serve"]
