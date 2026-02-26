FROM python:3.11-slim

# Environment settings
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

# Set working directory inside container
WORKDIR /app

# System dependencies (important for ML, Pillow, OpenCV)
RUN apt-get update && apt-get install -y \
    build-essential \
    libpq-dev \
    libglib2.0-0 \
    libsm6 \
    libxext6 \
    libxrender-dev \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies
COPY requirements.txt .
RUN pip install --upgrade pip && pip install --no-cache-dir -r requirements.txt

# Copy Django project into container
COPY . .

# Expose Django port
EXPOSE 8000

# Run Django server
CMD ["sh", "-c", "python manage.py migrate && python3 manage.py runserver 0.0.0.0:8000"]

