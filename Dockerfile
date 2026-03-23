# Dockerfile for Simulator IDE
#
# Build:
#   docker build -t simulator-ide .
#
# Run:
#   docker run -d -p 8080:8080 --name simulator simulator-ide
#
# Logs:
#   docker logs -f simulator
#
# Stop:
#   docker stop simulator

FROM python:3.11-slim

WORKDIR /app

# Install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application
COPY framework/ ./framework/
COPY tasks/ ./tasks/
COPY webapp.py .

# Environment
ENV PORT=8080
ENV HOST=0.0.0.0
ENV NO_BROWSER=1
ENV LOG_LEVEL=INFO

EXPOSE 8080

# Health check
HEALTHCHECK --interval=30s --timeout=5s --start-period=5s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8080/')" || exit 1

# Run
CMD ["python", "webapp.py"]
