"""
Standalone FakeStore API extractor utility.

This script can be used as a standalone utility or imported by Airflow DAGs.
"""

import sys
import argparse
from pathlib import Path
from extract_fakestore import FakeStoreAPIClient, save_raw_data, main as extract_main


def extract_fakestore_data(output_dir: str = "data") -> str:
    """
    Extract FakeStore API data and save to specified directory.
    
    Args:
        output_dir: Directory to save the extracted data
        
    Returns:
        Path to the saved file
    """
    # Ensure output directory exists
    Path(output_dir).mkdir(parents=True, exist_ok=True)
    
    # Initialize client and fetch data
    client = FakeStoreAPIClient()
    products = client.fetch_all_products()
    
    # Save to latest file for consistent reference
    output_path = f"{output_dir}/raw_fakestore_products_latest.json"
    save_raw_data(products, output_path)
    
    return output_path


def main():
    """Main CLI function."""
    parser = argparse.ArgumentParser(description="Extract data from FakeStore API")
    parser.add_argument(
        "--output-dir", 
        default="data",
        help="Output directory for extracted data (default: data)"
    )
    parser.add_argument(
        "--verbose", 
        action="store_true",
        help="Enable verbose logging"
    )
    
    args = parser.parse_args()
    
    if args.verbose:
        import logging
        logging.getLogger().setLevel(logging.DEBUG)
    
    try:
        output_path = extract_fakestore_data(args.output_dir)
        print(f"✓ Successfully extracted FakeStore API data to: {output_path}")
        return 0
        
    except Exception as e:
        print(f"❌ Extraction failed: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())