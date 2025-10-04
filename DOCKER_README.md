# Docker Deployment Guide

This guide explains how to deploy the E-commerce Data Pipeline using Docker and Apache Airflow.

## Prerequisites

- Docker Desktop installed and running
- At least 4GB RAM available for Docker
- At least 2 CPU cores recommended

## Quick Start

### For Linux/Mac:
```bash
chmod +x start-airflow.sh
./start-airflow.sh
```

### For Windows:
```cmd
start-airflow.bat
```

### Manual Setup:
```bash
# Create directories
mkdir -p logs config plugins

# Set environment variables (Linux/Mac)
echo "AIRFLOW_UID=$(id -u)" > .env

# Initialize Airflow
docker-compose up airflow-init

# Start services
docker-compose up -d
```

## Services

The Docker setup includes:

- **Airflow Webserver**: Web UI at http://localhost:8080
- **Airflow Scheduler**: Task scheduling and execution
- **PostgreSQL**: Database for Airflow metadata and pipeline data
- **Airflow Init**: One-time database initialization

## Default Credentials

- **Username**: airflow
- **Password**: airflow

## Directory Structure

The following directories are mounted into the Airflow containers:

```
├── dags/           # Airflow DAG definitions
├── data/           # Raw and processed data files
├── src/            # Python source code
├── logs/           # Airflow execution logs
├── config/         # Airflow configuration files
└── plugins/        # Custom Airflow plugins
```

## Useful Commands

```bash
# Start services
docker-compose up -d

# Stop services
docker-compose down

# View logs
docker-compose logs -f

# View specific service logs
docker-compose logs -f airflow-webserver
docker-compose logs -f airflow-scheduler
docker-compose logs -f postgres

# Restart services
docker-compose restart

# Remove all containers and volumes (CAUTION: This deletes all data)
docker-compose down -v

# Execute commands in Airflow container
docker-compose exec airflow-webserver bash

# Check service status
docker-compose ps
```

## Troubleshooting

### Common Issues

1. **Port 8080 already in use**
   - Change the port in docker-compose.yml: `"8081:8080"`

2. **Permission denied errors**
   - Ensure AIRFLOW_UID is set correctly in .env file
   - Run: `sudo chown -R $USER:$USER logs config plugins`

3. **Database connection errors**
   - Wait for PostgreSQL to fully start (check with `docker-compose logs postgres`)
   - Restart airflow services: `docker-compose restart airflow-webserver airflow-scheduler`

4. **Out of memory errors**
   - Increase Docker memory allocation to at least 4GB
   - Close other applications to free up memory

### Health Checks

- Airflow Web UI: http://localhost:8080/health
- PostgreSQL: `docker-compose exec postgres pg_isready -U airflow`

## Configuration

### Environment Variables (.env file)

- `AIRFLOW_UID`: User ID for Airflow processes
- `AIRFLOW_PROJ_DIR`: Project directory path
- `_AIRFLOW_WWW_USER_USERNAME`: Web UI username
- `_AIRFLOW_WWW_USER_PASSWORD`: Web UI password
- `_PIP_ADDITIONAL_REQUIREMENTS`: Extra Python packages

### Custom Configuration

To customize Airflow configuration:

1. Create `config/airflow.cfg`
2. Mount it in docker-compose.yml
3. Restart services

## Data Persistence

- PostgreSQL data is persisted in Docker volume `postgres-db-volume`
- Pipeline data files are stored in the `data/` directory
- Logs are stored in the `logs/` directory

## Security Notes

- Change default credentials in production
- Use environment variables for sensitive data
- Consider using Docker secrets for production deployments
- Restrict network access to Airflow web UI in production