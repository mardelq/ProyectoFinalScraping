"""
E-commerce Data Pipeline DAG

This DAG orchestrates the extraction, transformation, validation, and loading
of e-commerce product data from the FakeStore API.
"""

from datetime import datetime, timedelta
from pathlib import Path
import sys
import os

from airflow import DAG
from airflow.operators.python import PythonOperator
from airflow.utils.dates import days_ago

# Add src directory to Python path for imports
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'src'))

# Import our pipeline functions
from extract_fakestore import main as extract_data
from transform_data import main as transform_data
from validate_data import main as validate_data

# Default arguments for the DAG
default_args = {
    'owner': 'data-engineering',
    'depends_on_past': False,
    'start_date': days_ago(1),
    'email_on_failure': False,
    'email_on_retry': False,
    'retries': 1,
    'retry_delay': timedelta(minutes=5),
}

# Define the DAG
dag = DAG(
    'ecommerce_data_pipeline',
    default_args=default_args,
    description='E-commerce product data pipeline with extract, transform, validate, and load tasks',
    schedule_interval=timedelta(days=1),  # Run daily
    catchup=False,
    tags=['ecommerce', 'data-pipeline', 'etl'],
)


def extract_task(**context):
    """
    Extract task: Fetch product data from FakeStore API.
    
    This task calls the extract_fakestore.main() function to fetch
    product data and save it as raw JSON.
    """
    try:
        products = extract_data()
        
        # Log task completion
        print(f"Extract task completed successfully. Extracted {len(products)} products.")
        
        # Return metadata for downstream tasks
        return {
            'status': 'success',
            'products_count': len(products),
            'timestamp': datetime.now().isoformat()
        }
        
    except Exception as e:
        print(f"Extract task failed: {str(e)}")
        raise


def transform_task(**context):
    """
    Transform task: Clean and normalize the extracted data.
    
    This task calls the transform_data.main() function to clean,
    normalize, and standardize the raw product data.
    """
    try:
        # Get metadata from upstream task
        extract_metadata = context['task_instance'].xcom_pull(task_ids='extract')
        print(f"Processing data from extract task: {extract_metadata}")
        
        cleaned_products = transform_data()
        
        # Log task completion
        print(f"Transform task completed successfully. Cleaned {len(cleaned_products)} products.")
        
        # Return metadata for downstream tasks
        return {
            'status': 'success',
            'cleaned_products_count': len(cleaned_products),
            'timestamp': datetime.now().isoformat()
        }
        
    except Exception as e:
        print(f"Transform task failed: {str(e)}")
        raise


def validate_task(**context):
    """
    Validate task: Perform data quality checks on cleaned data.
    
    This task calls the validate_data.main() function to validate
    the cleaned data and generate quality reports.
    """
    try:
        # Get metadata from upstream task
        transform_metadata = context['task_instance'].xcom_pull(task_ids='transform')
        print(f"Validating data from transform task: {transform_metadata}")
        
        valid_products, validation_report = validate_data()
        
        # Log validation results
        summary = validation_report['validation_summary']
        print(f"Validate task completed successfully.")
        print(f"Validation Results:")
        print(f"  Total products: {summary['total_products']}")
        print(f"  Valid products: {summary['valid_products']}")
        print(f"  Invalid products: {summary['invalid_products']}")
        print(f"  Pass rate: {summary['validation_pass_rate']}%")
        
        # Check if validation pass rate meets threshold
        min_pass_rate = 80.0  # Minimum 80% pass rate
        if summary['validation_pass_rate'] < min_pass_rate:
            raise ValueError(f"Validation pass rate {summary['validation_pass_rate']}% is below threshold {min_pass_rate}%")
        
        # Return metadata for downstream tasks
        return {
            'status': 'success',
            'valid_products_count': len(valid_products),
            'validation_pass_rate': summary['validation_pass_rate'],
            'total_errors': summary['total_errors'],
            'timestamp': datetime.now().isoformat()
        }
        
    except Exception as e:
        print(f"Validate task failed: {str(e)}")
        raise


def load_task(**context):
    """
    Load task: Save validated data to final CSV format.
    
    This task creates the final output CSV file with validated data.
    The actual loading is already handled by the validate_data function,
    so this task serves as a final checkpoint and summary.
    """
    try:
        # Get metadata from upstream task
        validate_metadata = context['task_instance'].xcom_pull(task_ids='validate')
        print(f"Loading data from validate task: {validate_metadata}")
        
        # Verify that the validated data files exist
        data_dir = Path("data")
        validated_file = data_dir / "validated_fakestore_products_latest.csv"
        report_file = data_dir / "validation_report_latest.json"
        
        if not validated_file.exists():
            raise FileNotFoundError(f"Validated data file not found: {validated_file}")
        
        if not report_file.exists():
            raise FileNotFoundError(f"Validation report file not found: {report_file}")
        
        # Log successful completion
        print(f"Load task completed successfully.")
        print(f"Final validated data saved to: {validated_file}")
        print(f"Validation report saved to: {report_file}")
        print(f"Pipeline processed {validate_metadata['valid_products_count']} valid products")
        
        # Return final metadata
        return {
            'status': 'success',
            'final_products_count': validate_metadata['valid_products_count'],
            'validation_pass_rate': validate_metadata['validation_pass_rate'],
            'output_file': str(validated_file),
            'report_file': str(report_file),
            'timestamp': datetime.now().isoformat()
        }
        
    except Exception as e:
        print(f"Load task failed: {str(e)}")
        raise


# Define the tasks
extract_op = PythonOperator(
    task_id='extract',
    python_callable=extract_task,
    dag=dag,
    doc_md="""
    ## Extract Task
    
    Extracts product data from the FakeStore API and saves it as raw JSON.
    
    **Outputs:**
    - `data/raw_fakestore_products_<timestamp>.json`
    - `data/raw_fakestore_products_latest.json`
    
    **Requirements:** 1.1, 1.2, 1.3
    """,
)

transform_op = PythonOperator(
    task_id='transform',
    python_callable=transform_task,
    dag=dag,
    doc_md="""
    ## Transform Task
    
    Cleans, normalizes, and standardizes the raw product data.
    
    **Inputs:**
    - `data/raw_fakestore_products_latest.json`
    
    **Outputs:**
    - `data/cleaned_fakestore_products_<timestamp>.csv`
    - `data/cleaned_fakestore_products_latest.csv`
    
    **Requirements:** 2.1, 2.2, 2.3
    """,
)

validate_op = PythonOperator(
    task_id='validate',
    python_callable=validate_task,
    dag=dag,
    doc_md="""
    ## Validate Task
    
    Performs data quality checks and generates validation reports.
    
    **Inputs:**
    - `data/cleaned_fakestore_products_latest.csv`
    
    **Outputs:**
    - `data/validated_fakestore_products_<timestamp>.csv`
    - `data/validated_fakestore_products_latest.csv`
    - `data/validation_report_<timestamp>.json`
    - `data/validation_report_latest.json`
    
    **Requirements:** 3.1, 3.2
    """,
)

load_op = PythonOperator(
    task_id='load',
    python_callable=load_task,
    dag=dag,
    doc_md="""
    ## Load Task
    
    Final checkpoint that verifies all output files are created successfully.
    
    **Inputs:**
    - `data/validated_fakestore_products_latest.csv`
    - `data/validation_report_latest.json`
    
    **Requirements:** 5.1, 5.2, 5.3
    """,
)

# Set task dependencies: extract → transform → validate → load
extract_op >> transform_op >> validate_op >> load_op