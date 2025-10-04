"""
E-commerce Data Pipeline DAG

This DAG orchestrates the extraction, transformation, validation, and loading
of e-commerce product data from both FakeStore API and web scraping sources.
The pipeline merges data from both sources into a unified final dataset.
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
from scrape_webscraper_io import main as scrape_products
from transform_scraped_data import main as transform_scraped_data
from validate_scraped_data import main as validate_scraped_data
from merge_products import main as merge_products
from load_final_products import main as load_final_products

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
    description='E-commerce product data pipeline with API extraction, web scraping, data merging, and final loading',
    schedule_interval=timedelta(days=1),  # Run daily
    catchup=False,
    tags=['ecommerce', 'data-pipeline', 'etl', 'web-scraping'],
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
        print("Validate task completed successfully.")
        print("Validation Results:")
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


def scrape_products_task(**context):
    """
    Scrape products task: Extract product data from Webscraper.io test site.
    
    This task calls the scrape_webscraper_io.main() function to scrape
    product data and save it as raw JSON.
    """
    try:
        products = scrape_products()
        
        # Log task completion
        print(f"Scrape products task completed successfully. Scraped {len(products)} products.")
        
        # Return metadata for downstream tasks
        return {
            'status': 'success',
            'products_count': len(products),
            'timestamp': datetime.now().isoformat()
        }
        
    except Exception as e:
        print(f"Scrape products task failed: {str(e)}")
        raise


def transform_scraped_task(**context):
    """
    Transform scraped task: Clean and normalize the scraped data.
    
    This task calls the transform_scraped_data.main() function to clean,
    normalize, and standardize the raw scraped product data.
    """
    try:
        # Get metadata from upstream task
        scrape_metadata = context['task_instance'].xcom_pull(task_ids='scrape_products')
        print(f"Processing scraped data from scrape task: {scrape_metadata}")
        
        cleaned_products = transform_scraped_data()
        
        # Log task completion
        print(f"Transform scraped task completed successfully. Cleaned {len(cleaned_products)} products.")
        
        # Return metadata for downstream tasks
        return {
            'status': 'success',
            'cleaned_products_count': len(cleaned_products),
            'timestamp': datetime.now().isoformat()
        }
        
    except Exception as e:
        print(f"Transform scraped task failed: {str(e)}")
        raise


def validate_scraped_task(**context):
    """
    Validate scraped task: Perform data quality checks on cleaned scraped data.
    
    This task calls the validate_scraped_data.main() function to validate
    the cleaned scraped data and generate quality reports.
    """
    try:
        # Get metadata from upstream task
        transform_metadata = context['task_instance'].xcom_pull(task_ids='transform_scraped')
        print(f"Validating scraped data from transform task: {transform_metadata}")
        
        valid_products, validation_report = validate_scraped_data()
        
        # Log validation results
        summary = validation_report['validation_summary']
        print("Validate scraped task completed successfully.")
        print("Validation Results:")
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
        print(f"Validate scraped task failed: {str(e)}")
        raise


def merge_products_task(**context):
    """
    Merge products task: Combine validated data from both API and scraping sources.
    
    This task calls the merge_products.main() function to merge validated
    data from both FakeStore API and scraped sources into a unified dataset.
    """
    try:
        # Get metadata from upstream tasks
        validate_api_metadata = context['task_instance'].xcom_pull(task_ids='validate')
        validate_scraped_metadata = context['task_instance'].xcom_pull(task_ids='validate_scraped')
        
        print(f"Merging data from API validation: {validate_api_metadata}")
        print(f"Merging data from scraped validation: {validate_scraped_metadata}")
        
        merged_products, merge_report = merge_products()
        
        # Log merge results
        print("Merge products task completed successfully.")
        print("Merge Results:")
        print(f"  Total merged products: {len(merged_products)}")
        print(f"  API products: {merge_report.get('api_products_count', 0)}")
        print(f"  Scraped products: {merge_report.get('scraped_products_count', 0)}")
        print(f"  Duplicates removed: {merge_report.get('duplicates_removed', 0)}")
        
        # Return metadata for downstream tasks
        return {
            'status': 'success',
            'merged_products_count': len(merged_products),
            'api_products_count': merge_report.get('api_products_count', 0),
            'scraped_products_count': merge_report.get('scraped_products_count', 0),
            'duplicates_removed': merge_report.get('duplicates_removed', 0),
            'timestamp': datetime.now().isoformat()
        }
        
    except Exception as e:
        print(f"Merge products task failed: {str(e)}")
        raise


def load_final_products_task(**context):
    """
    Load final products task: Export final merged dataset with comprehensive reporting.
    
    This task calls the load_final_products.main() function to export the
    final merged dataset to CSV with data dictionary and comprehensive reporting.
    """
    try:
        # Get metadata from upstream task
        merge_metadata = context['task_instance'].xcom_pull(task_ids='merge_products')
        print(f"Loading final data from merge task: {merge_metadata}")
        
        # Call the main function which returns (final_products, load_report, export_paths)
        _, load_report, export_paths = load_final_products()
        
        # Extract data from the load_report
        summary = load_report.get('load_summary', {})
        
        # Log final load results
        print("Load final products task completed successfully.")
        print("Final Load Results:")
        print(f"  Final products exported: {summary.get('unique_products_loaded', 0)}")
        print(f"  Output file: {export_paths.get('final_csv', 'N/A')}")
        print(f"  Data dictionary: {export_paths.get('data_dictionary', 'N/A')}")
        
        # Return final metadata
        return {
            'status': 'success',
            'final_products_count': summary.get('unique_products_loaded', 0),
            'total_merged_processed': summary.get('total_merged_products', 0),
            'duplicates_excluded': summary.get('duplicate_products_excluded', 0),
            'multi_source_products': summary.get('multi_source_products', 0),
            'output_file': export_paths.get('final_csv', ''),
            'data_dictionary_file': export_paths.get('data_dictionary', ''),
            'timestamp': datetime.now().isoformat()
        }
        
    except Exception as e:
        print(f"Load final products task failed: {str(e)}")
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


# Define the scraping tasks
scrape_products_op = PythonOperator(
    task_id='scrape_products',
    python_callable=scrape_products_task,
    dag=dag,
    doc_md="""
    ## Scrape Products Task
    
    Scrapes product data from Webscraper.io test site and saves it as raw JSON.
    
    **Outputs:**
    - `data/raw_webscraper_products_<timestamp>.json`
    - `data/raw_webscraper_products_latest.json`
    
    **Requirements:** 1.1
    """,
)

transform_scraped_op = PythonOperator(
    task_id='transform_scraped',
    python_callable=transform_scraped_task,
    dag=dag,
    doc_md="""
    ## Transform Scraped Task
    
    Cleans, normalizes, and standardizes the raw scraped product data.
    
    **Inputs:**
    - `data/raw_webscraper_products_latest.json`
    
    **Outputs:**
    - `data/cleaned_webscraper_products_<timestamp>.csv`
    - `data/cleaned_webscraper_products_latest.csv`
    
    **Requirements:** 2.1, 2.2, 2.3
    """,
)

validate_scraped_op = PythonOperator(
    task_id='validate_scraped',
    python_callable=validate_scraped_task,
    dag=dag,
    doc_md="""
    ## Validate Scraped Task
    
    Performs data quality checks on cleaned scraped data and generates validation reports.
    
    **Inputs:**
    - `data/cleaned_webscraper_products_latest.csv`
    
    **Outputs:**
    - `data/validated_webscraper_products_<timestamp>.csv`
    - `data/validated_webscraper_products_latest.csv`
    - `data/scraped_validation_report_<timestamp>.json`
    - `data/scraped_validation_report_latest.json`
    
    **Requirements:** 3.1, 3.2
    """,
)

# Define the merging and final load tasks
merge_products_op = PythonOperator(
    task_id='merge_products',
    python_callable=merge_products_task,
    dag=dag,
    doc_md="""
    ## Merge Products Task
    
    Combines validated data from both API and scraping sources into a unified dataset.
    
    **Inputs:**
    - `data/validated_fakestore_products_latest.csv`
    - `data/validated_webscraper_products_latest.csv`
    
    **Outputs:**
    - `data/merged_products_<timestamp>.csv`
    - `data/merged_products_latest.csv`
    - `data/merge_report_<timestamp>.json`
    - `data/merge_report_latest.json`
    
    **Requirements:** 1.4, 2.4
    """,
)

load_final_products_op = PythonOperator(
    task_id='load_final_products',
    python_callable=load_final_products_task,
    dag=dag,
    doc_md="""
    ## Load Final Products Task
    
    Exports final merged dataset with comprehensive logging and data dictionary.
    
    **Inputs:**
    - `data/merged_products_latest.csv`
    
    **Outputs:**
    - `data/final_products_<timestamp>.csv`
    - `data/final_products_latest.csv`
    - `data/data_dictionary_<timestamp>.json`
    - `data/data_dictionary_latest.json`
    - `data/final_load_report_<timestamp>.json`
    - `data/final_load_report_latest.json`
    
    **Requirements:** 4.1, 4.2, 4.3
    """,
)

# Set task dependencies for API data pipeline: extract → transform → validate
extract_op >> transform_op >> validate_op

# Set task dependencies for scraping data pipeline: scrape_products → transform_scraped → validate_scraped
scrape_products_op >> transform_scraped_op >> validate_scraped_op

# Both validation tasks feed into merge_products, then load_final_products
[validate_op, validate_scraped_op] >> merge_products_op >> load_final_products_op