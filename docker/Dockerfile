# Use slim official Python base image
FROM python:3.12-slim

# Set system settings
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
WORKDIR /backend

# Install compilation essentials and libpq for PostgreSQL
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libpq-dev \
    gcc \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Copy backend requirements list
COPY ./backend/requirements.txt /backend/requirements.txt

# Upgrade pip and install libraries
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

# Copy backend code files
COPY ./backend /backend

# Expose FastAPI port
EXPOSE 8000

# Run ASGI dev/production server
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
