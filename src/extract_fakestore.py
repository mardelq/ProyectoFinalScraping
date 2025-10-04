"""
FakeStore API data extraction module.

This module provides functionality to fetch product data from the FakeStore API
and save it as raw JSON data for further processing.
"""

import json
import requests
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Any
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class FakeStoreAPIClient:
    """Client for interacting with the FakeStore API."""
    
    def __init__(self, base_url: str = "https://fakestoreapi.com"):
        """
        Initialize the FakeStore API client.
        
        Args:
            base_url: Base URL for the FakeStore API
        """
        self.base_url = base_url
        self.session = requests.Session()
        # Set timeout and retry configuration
        self.session.timeout = 30
        
    def fetch_all_products(self) -> List[Dict[str, Any]]:
        """
        Fetch all products from the FakeStore API.
        
        Returns:
            List of product dictionaries
            
        Raises:
            requests.RequestException: If API request fails
        """
        url = f"{self.base_url}/products"
        
        try:
            logger.info(f"Fetching products from {url}")
            response = self.session.get(url)
            response.raise_for_status()
            
            products = response.json()
            logger.info(f"Successfully fetched {len(products)} products")
            
            # Add metadata to each product
            for product in products:
                product['source'] = 'fakestore_api'
                product['extracted_at'] = datetime.now().isoformat()
            
            return products
            
        except requests.RequestException as e:
            logger.error(f"Failed to fetch products: {e}")
            raise
    
    def fetch_product_by_id(self, product_id: int) -> Dict[str, Any]:
        """
        Fetch a single product by ID.
        
        Args:
            product_id: ID of the product to fetch
            
        Returns:
            Product dictionary
            
        Raises:
            requests.RequestException: If API request fails
        """
        url = f"{self.base_url}/products/{product_id}"
        
        try:
            logger.info(f"Fetching product {product_id} from {url}")
            response = self.session.get(url)
            response.raise_for_status()
            
            product = response.json()
            # Add metadata
            product['source'] = 'fakestore_api'
            product['extracted_at'] = datetime.now().isoformat()
            
            return product
            
        except requests.RequestException as e:
            logger.error(f"Failed to fetch product {product_id}: {e}")
            raise


def save_raw_data(data: List[Dict[str, Any]], output_path: str) -> None:
    """
    Save raw product data to JSON file.
    
    Args:
        data: List of product dictionaries
        output_path: Path to save the JSON file
    """
    # Ensure the directory exists
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    
    try:
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        
        logger.info(f"Successfully saved {len(data)} products to {output_path}")
        
    except IOError as e:
        logger.error(f"Failed to save data to {output_path}: {e}")
        raise


def main():
    """Main function to extract FakeStore API data."""
    # Initialize API client
    client = FakeStoreAPIClient()
    
    # Fetch all products
    try:
        products = client.fetch_all_products()
        
        # Generate output filename with timestamp
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_path = f"data/raw_fakestore_products_{timestamp}.json"
        
        # Save raw data
        save_raw_data(products, output_path)
        
        # Also save as latest for consistent reference
        latest_path = "data/raw_fakestore_products_latest.json"
        save_raw_data(products, latest_path)
        
        logger.info("FakeStore API data extraction completed successfully")
        return products
        
    except Exception as e:
        logger.error(f"Data extraction failed: {e}")
        raise


if __name__ == "__main__":
    main()