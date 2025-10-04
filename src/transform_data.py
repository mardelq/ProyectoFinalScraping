"""
Data transformation module for e-commerce pipeline.

This module provides functionality to clean, normalize, and standardize
product data extracted from various sources.
"""

import json
import pandas as pd
import numpy as np
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Any, Optional
import logging
import re

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class DataTransformer:
    """Handles data cleaning, normalization, and standardization."""
    
    def __init__(self):
        """Initialize the data transformer with category mappings."""
        # Category standardization mapping
        self.category_mapping = {
            "men's clothing": "Clothing",
            "women's clothing": "Clothing", 
            "jewelery": "Jewelry",
            "jewelry": "Jewelry",
            "electronics": "Electronics",
            "books": "Books",
            "home & garden": "Home & Garden",
            "sports": "Sports & Outdoors",
            "toys": "Toys & Games",
            "beauty": "Beauty & Personal Care",
            "automotive": "Automotive"
        }
        
    def clean_data(self, raw_data: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Clean raw product data by removing nulls and invalid records.
        
        Args:
            raw_data: List of raw product dictionaries
            
        Returns:
            List of cleaned product dictionaries
        """
        cleaned_data = []
        
        for product in raw_data:
            # Skip products with missing critical fields
            if not self._has_required_fields(product):
                logger.warning(f"Skipping product {product.get('id', 'unknown')} - missing required fields")
                continue
                
            # Clean individual product
            cleaned_product = self._clean_product(product)
            if cleaned_product:
                cleaned_data.append(cleaned_product)
        
        logger.info(f"Cleaned data: {len(cleaned_data)} products from {len(raw_data)} raw products")
        return cleaned_data
    
    def _has_required_fields(self, product: Dict[str, Any]) -> bool:
        """
        Check if product has all required fields.
        
        Args:
            product: Product dictionary
            
        Returns:
            True if product has required fields, False otherwise
        """
        required_fields = ['id', 'title', 'price', 'category']
        
        for field in required_fields:
            if field not in product or product[field] is None or product[field] == '':
                return False
                
        # Check if price is valid number
        try:
            price = float(product['price'])
            if price <= 0:
                return False
        except (ValueError, TypeError):
            return False
            
        return True
    
    def _clean_product(self, product: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """
        Clean individual product data.
        
        Args:
            product: Raw product dictionary
            
        Returns:
            Cleaned product dictionary or None if invalid
        """
        try:
            cleaned = {
                'product_id': str(product['id']),
                'name': self._clean_text(product.get('title', '')),
                'price_usd': self._normalize_price(product['price']),
                'category': self._standardize_category(product.get('category', '')),
                'description': self._clean_text(product.get('description', '')),
                'source': product.get('source', 'unknown'),
                'extracted_at': product.get('extracted_at', ''),
                'processed_at': datetime.now().isoformat()
            }
            
            # Add rating information if available
            if 'rating' in product and isinstance(product['rating'], dict):
                cleaned['rating'] = product['rating'].get('rate', 0.0)
                cleaned['rating_count'] = product['rating'].get('count', 0)
            else:
                cleaned['rating'] = 0.0
                cleaned['rating_count'] = 0
            
            # Calculate quality score based on available data
            cleaned['quality_score'] = self._calculate_quality_score(cleaned)
            
            return cleaned
            
        except Exception as e:
            logger.error(f"Error cleaning product {product.get('id', 'unknown')}: {e}")
            return None
    
    def _clean_text(self, text: str) -> str:
        """
        Clean and normalize text fields.
        
        Args:
            text: Raw text string
            
        Returns:
            Cleaned text string
        """
        if not isinstance(text, str):
            return str(text) if text is not None else ''
        
        # Remove extra whitespace and normalize
        cleaned = re.sub(r'\s+', ' ', text.strip())
        
        # Remove any null bytes or control characters
        cleaned = re.sub(r'[\x00-\x1f\x7f-\x9f]', '', cleaned)
        
        return cleaned
    
    def _normalize_price(self, price: Any) -> float:
        """
        Normalize price to USD format.
        
        Args:
            price: Price value (can be string or number)
            
        Returns:
            Normalized price as float
        """
        try:
            # Convert to float and round to 2 decimal places
            normalized_price = round(float(price), 2)
            
            # Ensure price is positive
            if normalized_price <= 0:
                raise ValueError("Price must be positive")
                
            return normalized_price
            
        except (ValueError, TypeError) as e:
            logger.error(f"Error normalizing price '{price}': {e}")
            raise
    
    def _standardize_category(self, category: str) -> str:
        """
        Standardize product category using predefined mapping.
        
        Args:
            category: Raw category string
            
        Returns:
            Standardized category string
        """
        if not isinstance(category, str):
            return "Other"
        
        # Clean and normalize category
        cleaned_category = category.lower().strip()
        
        # Apply mapping
        standardized = self.category_mapping.get(cleaned_category, "Other")
        
        return standardized
    
    def _calculate_quality_score(self, product: Dict[str, Any]) -> float:
        """
        Calculate data quality score for the product.
        
        Args:
            product: Cleaned product dictionary
            
        Returns:
            Quality score between 0.0 and 1.0
        """
        score = 0.0
        max_score = 5.0
        
        # Check if name is meaningful (not just numbers/symbols)
        if product['name'] and len(product['name']) > 5:
            score += 1.0
        
        # Check if description exists and is meaningful
        if product['description'] and len(product['description']) > 20:
            score += 1.0
        
        # Check if price is reasonable (between $0.01 and $10,000)
        if 0.01 <= product['price_usd'] <= 10000:
            score += 1.0
        
        # Check if category is not "Other"
        if product['category'] != "Other":
            score += 1.0
        
        # Check if rating information is available
        if product['rating_count'] > 0:
            score += 1.0
        
        return round(score / max_score, 2)
    
    def remove_duplicates(self, data: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Remove duplicate products based on name and price combination.
        
        Args:
            data: List of product dictionaries
            
        Returns:
            List of unique products
        """
        seen = set()
        unique_data = []
        
        for product in data:
            # Create unique key based on name and price
            key = (product['name'].lower(), product['price_usd'])
            
            if key not in seen:
                seen.add(key)
                unique_data.append(product)
            else:
                logger.debug(f"Removing duplicate product: {product['name']}")
        
        logger.info(f"Removed {len(data) - len(unique_data)} duplicates")
        return unique_data


def load_raw_data(file_path: str) -> List[Dict[str, Any]]:
    """
    Load raw data from JSON file.
    
    Args:
        file_path: Path to the JSON file
        
    Returns:
        List of product dictionaries
    """
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        logger.info(f"Loaded {len(data)} products from {file_path}")
        return data
        
    except FileNotFoundError:
        logger.error(f"File not found: {file_path}")
        raise
    except json.JSONDecodeError as e:
        logger.error(f"Invalid JSON in file {file_path}: {e}")
        raise


def save_cleaned_data_csv(data: List[Dict[str, Any]], output_path: str) -> None:
    """
    Save cleaned data to CSV file.
    
    Args:
        data: List of cleaned product dictionaries
        output_path: Path to save the CSV file
    """
    # Ensure the directory exists
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    
    try:
        # Convert to DataFrame for easy CSV export
        df = pd.DataFrame(data)
        
        # Save to CSV
        df.to_csv(output_path, index=False, encoding='utf-8')
        
        logger.info(f"Successfully saved {len(data)} cleaned products to {output_path}")
        
    except Exception as e:
        logger.error(f"Failed to save data to {output_path}: {e}")
        raise


def main():
    """Main function to transform raw data."""
    # Input and output paths
    input_path = "data/raw_fakestore_products_latest.json"
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_path = f"data/cleaned_fakestore_products_{timestamp}.csv"
    latest_output_path = "data/cleaned_fakestore_products_latest.csv"
    
    try:
        # Load raw data
        raw_data = load_raw_data(input_path)
        
        # Initialize transformer
        transformer = DataTransformer()
        
        # Clean data
        cleaned_data = transformer.clean_data(raw_data)
        
        # Remove duplicates
        unique_data = transformer.remove_duplicates(cleaned_data)
        
        # Save cleaned data
        save_cleaned_data_csv(unique_data, output_path)
        save_cleaned_data_csv(unique_data, latest_output_path)
        
        logger.info("Data transformation completed successfully")
        logger.info(f"Processed {len(raw_data)} raw products -> {len(unique_data)} clean products")
        
        return unique_data
        
    except Exception as e:
        logger.error(f"Data transformation failed: {e}")
        raise


if __name__ == "__main__":
    main()