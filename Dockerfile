# Simple Docker image for AI Newsletter Generator
FROM python:3.11-slim

# Set working directory
WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements and install Python packages
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY main.py .

# Download NLTK data
RUN python -c "import nltk; nltk.download('punkt')"

# For AWS Lambda (optional)
RUN pip install awslambdaric

# Default command for local testing
CMD ["python", "main.py"]

# For Lambda deployment, use:
# CMD ["python", "-m", "awslambdaric", "main.lambda_handler"]