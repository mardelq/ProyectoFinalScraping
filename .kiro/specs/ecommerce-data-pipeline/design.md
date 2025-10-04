# Design Document

## Overview

The e-commerce data pipeline is a batch processing system built on Apache Airflow that orchestrates data extraction, transformation, validation, and loading. The system follows ETL patterns with comprehensive data quality checks and containerized deployment for consistent environments.

## Architecture

```mermaid
graph TD
    A[Webscraper.io Scraper] --> C[Raw Scraped Data]
    B[FakeStore API] --> D[Raw API Data]
    
    C --> E[Transform Scraped]
    D --> F[Transform API Data]
    
    E --> G[Validate Scraped]
    F --> H[Validate API Data]
    
    G --> I[Merge Products]
    H --> I
    
    I --> J[Load Final Products]
    J --> K[PostgreSQL]
    J --> L[Final CSV Export]
    
    subgraph "Airflow DAG Extended"
        M[Scrape Products] --> N[Transform Scraped]
        O[Extract FakeStore] --> P[Transform API]
        N --> Q[Validate Scraped]
        P --> R[Validate API]
        Q --> S[Merge Products]
        R --> S
        S --> T[Load Final]
    end
    
    subgraph "Data Quality"
        U[Scraped Data Validation]
        V[API Data Validation]
        W[Merged Data Validation]
    end
    
    subgraph "Storage"
        X[PostgreSQL Database]
        Y[CSV Files]
        Z[Data Dictionary]
    end
```

**Architecture Principles:**
- **Batch Processing**: Scheduled execution for reliable, repeatable data processing
- **Containerization**: Docker-based deployment for environment consistency
- **Data Quality First**: Validation gates prevent bad data from entering storage
- **Observability**: Comprehensive logging and monitoring through Airflow UI

## Components and Interfaces

### 1. Data Extraction Layer

**Web Scraper Component**
- Framework: BeautifulSoup4 + Requests + Selenium (if needed)
- Target: Webscraper.io test site product pages
- Output: Raw scraped product data (name, price, category, description, image_url)
- Error handling: Retry logic with exponential backoff, user-agent rotation
- Rate limiting: Respectful scraping with delays between requests

**API Client Component**
- Target: FakeStore API (https://fakestoreapi.com/products)
- Output: Structured product data
- Rate limiting: Respect API limits
- Authentication: None required for FakeStore API

**Data Merger**
- Combines validated scraped and API data
- Handles schema differences between sources
- Deduplicates products based on name/price similarity
- Generates unified data format with source tracking
- Ensures schema consistency across merged dataset

### 2. Data Transformation Layer

**Data Cleaner**
- Null value handling: Remove records with missing critical fields
- Duplicate detection: Based on product name + price combination
- Text normalization: Trim whitespace, standardize case

**Price Normalizer**
- Currency conversion to USD
- Price validation (numeric, positive values)
- Exchange rate handling (static rates for MVP)

**Category Standardizer**
- Predefined taxonomy mapping
- Fallback to "Other" for unmapped categories
- Category validation rules

### 3. Data Validation Layer

**Validation Engine**
- Framework: Great Expectations or Pandera
- Rules: Price > 0, required fields, category validation
- Output: Validation report with pass/fail status

**Quality Reporter**
- Generates HTML/JSON quality reports
- Calculates data quality metrics
- Stores validation history

### 4. Data Loading Layer

**Database Loader**
- Target: PostgreSQL database
- Connection pooling for performance
- Transaction management for data integrity
- Retry logic for connection failures

**File Exporter**
- CSV export for backup/analysis
- Data dictionary generation
- Metadata capture (execution timestamp, record counts)

### 5. Orchestration Layer

**Airflow DAG**
- 4 sequential tasks with dependencies
- Task failure handling and alerting
- Execution logging and monitoring
- Configurable scheduling (daily/weekly)

## Data Models

### Raw Product Schema
```python
{
    "id": "string",
    "name": "string", 
    "price": "float",
    "category": "string",
    "description": "string",
    "source": "string",  # "scraper" or "api"
    "extracted_at": "datetime"
}
```

### Clean Product Schema
```python
{
    "product_id": "string",
    "name": "string",
    "price_usd": "float",
    "category": "string",
    "description": "string",
    "source": "string",
    "processed_at": "datetime",
    "quality_score": "float"
}
```

### Database Tables
- `products`: Clean product data
- `pipeline_runs`: Execution metadata
- `data_quality_reports`: Validation results

## Error Handling

**Extraction Errors**
- Network timeouts: Retry with exponential backoff
- Parsing errors: Log and skip malformed data
- API rate limits: Implement request throttling

**Transformation Errors**
- Invalid data types: Log and exclude from processing
- Currency conversion failures: Flag for manual review
- Category mapping failures: Assign to "Other" category

**Validation Errors**
- Critical rule failures: Halt pipeline execution
- Warning-level issues: Log but continue processing
- Generate detailed error reports

**Loading Errors**
- Database connection failures: Retry with backoff
- Constraint violations: Log and skip problematic records
- Disk space issues: Alert administrators

## Testing Strategy

**Unit Tests**
- Individual component testing (scrapers, transformers, validators)
- Mock external dependencies (APIs, databases)
- Data transformation logic validation

**Integration Tests**
- End-to-end DAG execution
- Database connectivity and operations
- File system operations

**Data Quality Tests**
- Schema validation tests
- Data integrity checks
- Performance benchmarks

**Container Tests**
- Docker image building and startup
- Service connectivity (Airflow ↔ PostgreSQL)
- Environment variable configuration

## Deployment Architecture

**Container Structure**
- `airflow-webserver`: Airflow UI and scheduler
- `airflow-worker`: Task execution
- `postgres`: Data storage
- `redis`: Airflow message broker (if using CeleryExecutor)

**Volume Mounts**
- `/dags`: Airflow DAG definitions
- `/data`: Raw and processed data files
- `/logs`: Execution logs
- `/postgres-data`: Database persistence

**Environment Configuration**
- Database connection strings
- API endpoints and credentials
- File system paths
- Airflow configuration parameters