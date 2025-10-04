@echo off
REM E-commerce Data Pipeline - Airflow Docker Setup for Windows

echo Starting E-commerce Data Pipeline with Airflow...

REM Check if Docker is running
docker info >nul 2>&1
if errorlevel 1 (
    echo Error: Docker is not running. Please start Docker Desktop first.
    pause
    exit /b 1
)

REM Create necessary directories
if not exist "logs" mkdir logs
if not exist "config" mkdir config
if not exist "plugins" mkdir plugins

REM Set up environment variables
echo Setting up Airflow directories...
echo AIRFLOW_UID=50000 > .env
echo AIRFLOW_PROJ_DIR=. >> .env
echo _AIRFLOW_WWW_USER_USERNAME=airflow >> .env
echo _AIRFLOW_WWW_USER_PASSWORD=airflow >> .env
echo _PIP_ADDITIONAL_REQUIREMENTS=requests beautifulsoup4 pandas great-expectations psycopg2-binary >> .env

REM Initialize Airflow database
echo Initializing Airflow database...
docker-compose up airflow-init

REM Start all services
echo Starting Airflow services...
docker-compose up -d

echo.
echo ✅ Airflow is starting up!
echo 📊 Web UI will be available at: http://localhost:8080
echo 👤 Username: airflow
echo 🔑 Password: airflow
echo.
echo To stop the services, run: docker-compose down
echo To view logs, run: docker-compose logs -f
pause