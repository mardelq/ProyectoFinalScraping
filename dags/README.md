# E-commerce Data Pipeline DAG

## Overview

The `ecommerce_data_pipeline` DAG orchestrates the complete ETL process for e-commerce product data from the FakeStore API.

## DAG Structure

```
extract → transform → validate → load
```

### Tasks

1. **Extract Task** (`extract`)
   - Fetches product data from FakeStore API
   - Saves raw data as JSON files
   - Requirements: 1.1, 1.2, 1.3

2. **Transform Task** (`transform`)
   - Cleans and normalizes raw data
   - Removes duplicates and standardizes categories
   - Saves cleaned data as CSV files
   - Requirements: 2.1, 2.2, 2.3

3. **Validate Task** (`validate`)
   - Performs data quality checks
   - Generates validation reports
   - Ensures data meets quality thresholds
   - Requirements: 3.1, 3.2

4. **Load Task** (`load`)
   - Final checkpoint and verification
   - Confirms all output files are created
   - Requirements: 5.1, 5.2, 5.3

## Schedule

- **Frequency**: Daily
- **Start Date**: Yesterday (for immediate availability)
- **Catchup**: Disabled

## Configuration

- **Retries**: 1 attempt with 5-minute delay
- **Timeout**: Default Airflow timeout
- **Email Alerts**: Disabled (can be configured)

## Data Flow

```
FakeStore API → Raw JSON → Cleaned CSV → Validated CSV + Report
```

## Output Files

- `data/raw_fakestore_products_latest.json` - Latest raw data
- `data/cleaned_fakestore_products_latest.csv` - Latest cleaned data  
- `data/validated_fakestore_products_latest.csv` - Latest validated data
- `data/validation_report_latest.json` - Latest validation report

## Monitoring

- Use Airflow UI to monitor task execution
- Check logs for detailed error messages
- Validation task will fail if pass rate < 80%

## Dependencies

Ensure the following Python modules are available:
- `src/extract_fakestore.py`
- `src/transform_data.py` 
- `src/validate_data.py`