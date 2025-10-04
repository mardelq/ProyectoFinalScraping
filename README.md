# E-commerce Data Pipeline

A comprehensive data pipeline built with Apache Airflow that extracts, transforms, validates, and loads e-commerce product data from the FakeStore API. The pipeline includes data quality validation, error handling, and containerized deployment for reliable data processing.

## 🏗️ Architecture Overview

The pipeline follows a modern ETL (Extract, Transform, Load) architecture with data quality gates:

```
┌─────────────────┐    ┌──────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Extract       │    │   Transform      │    │   Validate      │    │     Load        │
│                 │    │                  │    │                 │    │                 │
│ • FakeStore API │───▶│ • Clean data     │───▶│ • Quality checks│───▶│ • Save CSV      │
│ • Save raw JSON │    │ • Normalize      │    │ • Generate      │    │ • Create report │
│                 │    │ • Standardize    │    │   reports       │    │                 │
└─────────────────┘    └──────────────────┘    └─────────────────┘    └─────────────────┘
```

### Key Components

- **Apache Airflow**: Orchestrates the entire pipeline with task dependencies and monitoring
- **FakeStore API**: External data source providing product information
- **Data Validation**: Quality checks using configurable validation rules
- **Docker**: Containerized deployment for consistent environments
- **PostgreSQL**: Metadata storage for Airflow

## 📁 Project Structure

```
ecommerce-data-pipeline/
├── dags/                           # Airflow DAG definitions
│   ├── ecommerce_data_pipeline.py  # Main pipeline DAG
│   └── README.md                   # DAG documentation
├── src/                            # Python source code
│   ├── extract_fakestore.py        # Data extraction logic
│   ├── transform_data.py           # Data transformation logic
│   ├── validate_data.py            # Data validation logic
│   └── test_*.py                   # Unit tests
├── data/                           # Data storage
│   ├── raw_*.json                  # Raw extracted data
│   ├── cleaned_*.csv               # Transformed data
│   ├── validated_*.csv             # Final validated data
│   └── validation_report_*.json    # Quality reports
├── config/                         # Airflow configuration
├── logs/                           # Execution logs
├── plugins/                        # Custom Airflow plugins
├── docker-compose.yml              # Docker services definition
├── requirements.txt                # Python dependencies
├── start-airflow.sh               # Linux/Mac startup script
├── start-airflow.bat              # Windows startup script
└── README.md                      # This file
```

## 🚀 Quick Start

### Prerequisites

- **Docker Desktop** installed and running
- **Minimum 4GB RAM** available for Docker
- **2+ CPU cores** recommended
- **Internet connection** for API access

### Option 1: Automated Setup (Recommended)

**For Linux/Mac:**
```bash
chmod +x start-airflow.sh
./start-airflow.sh
```

**For Windows:**
```cmd
start-airflow.bat
```

### Option 2: Manual Setup

1. **Create required directories:**
```bash
mkdir -p logs config plugins
```

2. **Set up environment variables:**
```bash
# Linux/Mac
echo "AIRFLOW_UID=$(id -u)" > .env
echo "AIRFLOW_PROJ_DIR=." >> .env
echo "_AIRFLOW_WWW_USER_USERNAME=airflow" >> .env
echo "_AIRFLOW_WWW_USER_PASSWORD=airflow" >> .env

# Windows (PowerShell)
"AIRFLOW_UID=50000" | Out-File -FilePath .env -Encoding utf8
"AIRFLOW_PROJ_DIR=." | Out-File -FilePath .env -Append -Encoding utf8
"_AIRFLOW_WWW_USER_USERNAME=airflow" | Out-File -FilePath .env -Append -Encoding utf8
"_AIRFLOW_WWW_USER_PASSWORD=airflow" | Out-File -FilePath .env -Append -Encoding utf8
```

3. **Initialize Airflow database:**
```bash
docker-compose up airflow-init
```

4. **Start all services:**
```bash
docker-compose up -d
```

## 🎯 Running the Pipeline

### 1. Access Airflow Web UI

Once the services are running, open your browser and navigate to:
- **URL**: http://localhost:8080
- **Username**: `airflow`
- **Password**: `airflow`

### 2. Enable and Trigger the DAG

1. In the Airflow UI, find the `ecommerce_data_pipeline` DAG
2. Toggle the switch to **enable** the DAG
3. Click the **play button** (▶️) to trigger a manual run
4. Monitor the progress in the **Graph View** or **Tree View**

### 3. Pipeline Execution Flow

The pipeline executes four sequential tasks:

1. **Extract** (⬇️): Fetches product data from FakeStore API
   - Duration: ~30 seconds
   - Output: `data/raw_fakestore_products_latest.json`

2. **Transform** (🔄): Cleans and normalizes the data
   - Duration: ~15 seconds  
   - Output: `data/cleaned_fakestore_products_latest.csv`

3. **Validate** (✅): Performs quality checks
   - Duration: ~10 seconds
   - Output: `data/validated_fakestore_products_latest.csv`
   - Output: `data/validation_report_latest.json`

4. **Load** (💾): Final verification and logging
   - Duration: ~5 seconds
   - Confirms all files are created successfully

### 4. Monitoring and Logs

- **Task Status**: View real-time status in the Airflow UI
- **Logs**: Click on any task to view detailed execution logs
- **Data Quality**: Check `validation_report_latest.json` for quality metrics
- **System Logs**: Use `docker-compose logs -f` for container logs

## 📊 Data Flow and Outputs

### Input Data Source
- **FakeStore API**: https://fakestoreapi.com/products
- **Format**: JSON with product information (id, title, price, category, description, image)
- **Volume**: ~20 products (sample dataset)

### Data Transformations
1. **Cleaning**: Remove null values, trim whitespace
2. **Normalization**: Standardize price formats, convert to USD
3. **Standardization**: Map categories to consistent taxonomy
4. **Validation**: Check data types, ranges, and business rules

### Output Files
- **Raw Data**: `data/raw_fakestore_products_YYYYMMDD_HHMMSS.json`
- **Cleaned Data**: `data/cleaned_fakestore_products_YYYYMMDD_HHMMSS.csv`
- **Validated Data**: `data/validated_fakestore_products_YYYYMMDD_HHMMSS.csv`
- **Quality Report**: `data/validation_report_YYYYMMDD_HHMMSS.json`
- **Latest Versions**: Files with `_latest` suffix for easy access

## 🔧 Configuration

### Pipeline Schedule
- **Default**: Daily execution at midnight
- **Modify**: Edit `schedule_interval` in `dags/ecommerce_data_pipeline.py`
- **Manual**: Trigger runs anytime via Airflow UI

### Data Validation Rules
Current validation checks in `src/validate_data.py`:
- Price must be greater than 0
- Required fields: id, title, price, category
- Category must be from predefined list
- Title length between 1-200 characters

### Environment Variables
Key settings in `.env` file:
```bash
AIRFLOW_UID=50000                    # User ID for file permissions
AIRFLOW_PROJ_DIR=.                   # Project directory
_AIRFLOW_WWW_USER_USERNAME=airflow   # Web UI username
_AIRFLOW_WWW_USER_PASSWORD=airflow   # Web UI password
```

## 🛠️ Development and Testing

### Running Tests
```bash
# Run all tests
docker-compose exec airflow-webserver python -m pytest src/test_*.py -v

# Run specific test file
docker-compose exec airflow-webserver python -m pytest src/test_extract_fakestore.py -v
```

### Adding New Validation Rules
1. Edit `src/validate_data.py`
2. Add validation logic in the `validate_product()` function
3. Update tests in `src/test_validate_data.py`
4. Restart Airflow services: `docker-compose restart`

### Modifying Data Sources
1. Update extraction logic in `src/extract_fakestore.py`
2. Adjust transformation rules in `src/transform_data.py`
3. Update validation schema in `src/validate_data.py`
4. Test changes and update documentation

## 📈 Monitoring and Troubleshooting

### Health Checks
- **Airflow Web UI**: http://localhost:8080/health
- **Service Status**: `docker-compose ps`
- **Database**: `docker-compose exec postgres pg_isready -U airflow`

### Common Issues and Solutions

**1. Port 8080 already in use**
```bash
# Change port in docker-compose.yml
ports:
  - "8081:8080"  # Use port 8081 instead
```

**2. Permission denied errors**
```bash
# Fix file permissions
sudo chown -R $USER:$USER logs config plugins data
```

**3. Pipeline fails with API errors**
- Check internet connection
- Verify FakeStore API is accessible: https://fakestoreapi.com/products
- Review task logs in Airflow UI for detailed error messages

**4. Out of memory errors**
- Increase Docker memory allocation to 4GB+
- Close other applications to free memory
- Monitor resource usage: `docker stats`

### Useful Commands
```bash
# View all service logs
docker-compose logs -f

# View specific service logs
docker-compose logs -f airflow-scheduler
docker-compose logs -f postgres

# Restart services
docker-compose restart

# Stop all services
docker-compose down

# Clean restart (removes all data)
docker-compose down -v && docker-compose up -d

# Execute commands in Airflow container
docker-compose exec airflow-webserver bash

# Check data files
ls -la data/
```

## 🔒 Security Considerations

### Production Deployment
- Change default Airflow credentials
- Use environment variables for sensitive data
- Implement proper network security (firewalls, VPNs)
- Enable HTTPS for web UI access
- Regular security updates for Docker images

### Data Privacy
- No sensitive data is processed in this sample pipeline
- Implement data encryption for sensitive workloads
- Follow data retention policies
- Audit data access and modifications

## 📚 Additional Resources

### Documentation
- [Apache Airflow Documentation](https://airflow.apache.org/docs/)
- [Docker Compose Documentation](https://docs.docker.com/compose/)
- [FakeStore API Documentation](https://fakestoreapi.com/docs)

### Architecture Details
- See `DOCKER_README.md` for detailed Docker setup information
- See `dags/README.md` for DAG-specific documentation
- See `.kiro/specs/ecommerce-data-pipeline/` for detailed requirements and design

### Support
- Check Airflow UI logs for task-specific issues
- Review Docker container logs for infrastructure issues
- Validate data quality reports for data-related problems

---

**Pipeline Status**: ✅ Production Ready  
**Last Updated**: October 2025  
**Maintainer**: Data Engineering Team