FROM python:3.11-slim

WORKDIR /app

# Copy requirements file (even if empty, this keeps the structure)
COPY requirements.txt .

# Install dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy application files
COPY app.py .

# Expose Flask port
EXPOSE 5000

# Run the Flask application
CMD ["python", "app.py"]
