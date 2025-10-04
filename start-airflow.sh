#!/bin/bash

# E-commerce Data Pipeline - Airflow Docker Setup
echo "Starting E-commerce Data Pipeline with Airflow..."

# Check if Docker is running
if ! docker info > /dev/null 2>&1; then
    echo "Error: Docker is not running. Please start Docker first."
    exit 1
fi

# Create necessary directories
mkdir -p ./logs ./config ./plugins

# Set proper permissions for Airflow
echo "Setting up Airflow directories..."
echo -e "AIRFLOW_UID=$(id -u)" > .env
echo -e "AIRFLOW_PROJ_DIR=." >> .env
echo -e "_AIRFLOW_WWW_USER_USERNAME=airflow" >> .env
echo -e "_AIRFLOW_WWW_USER_PASSWORD=airflow" >> .env
echo -e "_PIP_ADDITIONAL_REQUIREMENTS=requests beautifulsoup4 pandas great-expectations psycopg2-binary" >> .env

# Initialize Airflow database
echo "Initializing Airflow database..."
docker-compose up airflow-init

# Start all services
echo "Starting Airflow services..."
docker-compose up -d

echo ""
echo "✅ Airflow is starting up!"
echo "📊 Web UI will be available at: http://localhost:8080"
echo "👤 Username: airflow"
echo "🔑 Password: airflow"
echo ""
echo "To stop the services, run: docker-compose down"
echo "To view logs, run: docker-compose logs -f"