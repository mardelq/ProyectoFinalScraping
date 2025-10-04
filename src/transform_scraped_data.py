"""
Scraped data transformation module for e-commerce pipeline.

This module provides functionality to clean, normalize, and standardize
product data scraped from Webscraper.io test site.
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


class ScrapedDataTransformer:
    """Handles cleaning, normalization, and standardization of scraped data."""
    
    def __init__(self):
        """Initialize the scraped data transformer with category mappings."""
        # Category standardization mapping for scraped data
        self.category_mapping = {
            "computers": "Computers",
            "computer": "Computers",
            "laptops": "Computers",
            "laptop": "Computers",
            "phones": "Electronics",
            "phone": "Electronics",
            "mobile": "Electronics",
            "tablets": "Electronics",
            "tablet": "Electronics",
            "electronics": "Electronics",
            "clothing": "Clothing",
            "fashion": "Clothing",
            "books": "Books",
            "home": "Home & Garden",
            "garden": "Home & Garden",
            "sports": "Sports & Outdoors",
            "toys": "Toys & Games",
            "beauty": "Beauty & Personal Care",
            "automotive": "Automotive",
            "unknown": "Other"
        }
        
    def clean_scraped_data(self, raw_data: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Clean raw scraped product data by removing nulls and invalid records.
        
        Args:
            raw_data: List of raw scraped product dictionaries
            
        Returns:
            List of cleaned product dictionaries
        """
        cleaned_data = []
        
        for i, product in enumerate(raw_data):
            # Skip products with missing critical fields
            if not self._has_required_fields(product):
                logger.warning(f"Skipping scraped product {i} - missing required fields")
                continue
                
            # Clean individual product
            cleaned_product = self._clean_scraped_product(product, i)
            if cleaned_product:
                cleaned_data.append(cleaned_product)
        
        logger.info(f"Cleaned scraped data: {len(cleaned_data)} products from {len(raw_data)} raw products")
        return cleaned_data
    
    def _has_required_fields(self, product: Dict[str, Any]) -> bool:
        """
        Check if scraped product has all required fields.
        
        Args:
            product: Scraped product dictionary
            
        Returns:
            True if product has required fields, False otherwise
        """
        # For scraped data, we need at least name, price, and source
        required_fields = ['name', 'price', 'source']
        
        for field in required_fields:
            if field not in product or product[field] is None:
                return False
        
        # Check if name is meaningful (not just "Unknown" or empty)
        if not product['name'] or product['name'].strip() in ['Unknown', '', 'Test Sites']:
            # If name is generic, we can still use it if we have other data
            pass
                
        # Check if price is valid number
        try:
            price = float(product['price'])
            if price <= 0:
                return False
        except (ValueError, TypeError):
            return False
            
        return True
    
    def _clean_scraped_product(self, product: Dict[str, Any], index: int) -> Optional[Dict[str, Any]]:
        """
        Clean individual scraped product data.
        
        Args:
            product: Raw scraped product dictionary
            index: Product index for generating ID
            
        Returns:
            Cleaned product dictionary or None if invalid
        """
        try:
            # Generate product ID from URL or use index
            product_id = self._extract_product_id(product.get('url', ''), index)
            
            # Clean and enhance product name
            name = self._enhance_product_name(product)
            
            cleaned = {
                'product_id': product_id,
                'name': name,
                'price_usd': self._normalize_price(product['price']),
                'category': self._standardize_category(product.get('category', 'Unknown')),
                'description': self._clean_text(product.get('description', '')),
                'image_url': product.get('image_url', ''),
                'source_url': product.get('url', ''),
                'source': product.get('source', 'webscraper_io'),
                'extracted_at': product.get('extracted_at', ''),
                'processed_at': datetime.now().isoformat()
            }
            
            # Add price text for reference
            cleaned['price_text'] = product.get('price_text', '')
            
            # Calculate quality score based on available data
            cleaned['quality_score'] = self._calculate_quality_score(cleaned)
            
            return cleaned
            
        except Exception as e:
            logger.error(f"Error cleaning scraped product {index}: {e}")
            return None
    
    def _extract_product_id(self, url: str, index: int) -> str:
        """
        Extract product ID from URL or generate one.
        
        Args:
            url: Product URL
            index: Product index as fallback
            
        Returns:
            Product ID string
        """
        if url and '/product/' in url:
            # Extract ID from URL like /product/123
            match = re.search(r'/product/(\d+)', url)
            if match:
                return f"scraped_{match.group(1)}"
        
        # Fallback to index-based ID
        return f"scraped_{index + 1:03d}"
    
    def _enhance_product_name(self, product: Dict[str, Any]) -> str:
        """
        Enhance product name using available information.
        
        Args:
            product: Product dictionary
            
        Returns:
            Enhanced product name
        """
        name = self._clean_text(product.get('name', ''))
        description = self._clean_text(product.get('description', ''))
        category = product.get('category', 'Unknown')
        
        # If name is generic or empty, try to create a better name
        if not name or name in ['Unknown', 'Test Sites', '']:
            # Try to use description or category to create a name
            if description:
                # Use first part of description as name
                desc_parts = description.split(',')
                if desc_parts:
                    name = desc_parts[0].strip()
            
            # If still no good name, use category + generic term
            if not name or len(name) < 3:
                if category != 'Unknown':
                    name = f"{category} Product"
                else:
                    name = "Product"
        
        return name
    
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
        Calculate data quality score for the scraped product.
        
        Args:
            product: Cleaned product dictionary
            
        Returns:
            Quality score between 0.0 and 1.0
        """
        score = 0.0
        max_score = 5.0
        
        # Check if name is meaningful (not generic)
        if (product['name'] and 
            len(product['name']) > 3 and 
            product['name'] not in ['Product', 'Unknown', 'Test Sites']):
            score += 1.0
        
        # Check if description exists and is meaningful
        if product['description'] and len(product['description']) > 5:
            score += 1.0
        
        # Check if price is reasonable (between $0.01 and $10,000)
        if 0.01 <= product['price_usd'] <= 10000:
            score += 1.0
        
        # Check if category is not "Other"
        if product['category'] != "Other":
            score += 1.0
        
        # Check if image URL is available
        if product['image_url']:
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
            # Create unique key based on name, price, and description
            key = (
                product['name'].lower(), 
                product['price_usd'],
                product['description'][:50] if product['description'] else ''
            )
            
            if key not in seen:
                seen.add(key)
                unique_data.append(product)
            else:
                logger.debug(f"Removing duplicate scraped product: {product['name']}")
        
        logger.info(f"Removed {len(data) - len(unique_data)} duplicates from scraped data")
        return unique_data


def load_raw_scraped_data(file_path: str) -> List[Dict[str, Any]]:
    """
    Load raw scraped data from JSON file.
    
    Args:
        file_path: Path to the JSON file
        
    Returns:
        List of scraped product dictionaries
    """
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        logger.info(f"Loaded {len(data)} scraped products from {file_path}")
        return data
        
    except FileNotFoundError:
        logger.error(f"File not found: {file_path}")
        raise
    except json.JSONDecodeError as e:
        logger.error(f"Invalid JSON in file {file_path}: {e}")
        raise


def save_cleaned_scraped_data_csv(data: List[Dict[str, Any]], output_path: str) -> None:
    """
    Save cleaned scraped data to CSV file.
    
    Args:
        data: List of cleaned scraped product dictionaries
        output_path: Path to save the CSV file
    """
    # Ensure the directory exists
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    
    try:
        # Convert to DataFrame for easy CSV export
        df = pd.DataFrame(data)
        
        # Save to CSV
        df.to_csv(output_path, index=False, encoding='utf-8')
        
        logger.info(f"Successfully saved {len(data)} cleaned scraped products to {output_path}")
        
    except Exception as e:
        logger.error(f"Failed to save scraped data to {output_path}: {e}")
        raise


def main():
    """Main function to transform raw scraped data."""
    # Input and output paths
    input_path = "data/raw_webscraper_products_latest.json"
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_path = f"data/cleaned_webscraper_products_{timestamp}.csv"
    latest_output_path = "data/cleaned_webscraper_products_latest.csv"
    
    try:
        # Load raw scraped data
        raw_data = load_raw_scraped_data(input_path)
        
        # Initialize transformer
        transformer = ScrapedDataTransformer()
        
        # Clean scraped data
        cleaned_data = transformer.clean_scraped_data(raw_data)
        
        # Remove duplicates
        unique_data = transformer.remove_duplicates(cleaned_data)
        
        # Save cleaned data
        save_cleaned_scraped_data_csv(unique_data, output_path)
        save_cleaned_scraped_data_csv(unique_data, latest_output_path)
        
        logger.info("Scraped data transformation completed successfully")
        logger.info(f"Processed {len(raw_data)} raw scraped products -> {len(unique_data)} clean products")
        
        return unique_data
        
    except Exception as e:
        logger.error(f"Scraped data transformation failed: {e}")
        raise


if __name__ == "__main__":
    main()