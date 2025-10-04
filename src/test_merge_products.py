"""
Test module for product merger functionality.

This module contains unit tests for the ProductMerger class and related functions.
"""

import unittest
from unittest.mock import patch, mock_open
import pandas as pd
from datetime import datetime
import json
import tempfile
import os

from merge_products import (
    ProductMerger, 
    load_validated_data_csv, 
    save_merged_products_csv,
    save_merge_report
)


class TestProductMerger(unittest.TestCase):
    """Test cases for ProductMerger class."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.merger = ProductMerger()
        
        # Sample FakeStore data
        self.sample_fakestore_data = [
            {
                'product_id': '1',
                'name': 'Test Product 1',
                'price_usd': 29.99,
                'category': 'Clothing',
                'description': 'A test product',
                'source': 'fakestore_api',
                'extracted_at': '2025-01-01T00:00:00',
                'processed_at': '2025-01-01T00:01:00',
                'quality_score': 1.0,
                'rating': 4.5,
                'rating_count': 100
            },
            {
                'product_id': '2',
                'name': 'Another Product',
                'price_usd': 49.99,
                'category': 'Electronics',
                'description': 'Another test product',
                'source': 'fakestore_api',
                'extracted_at': '2025-01-01T00:00:00',
                'processed_at': '2025-01-01T00:01:00',
                'quality_score': 0.9,
                'rating': 4.0,
                'rating_count': 50
            }
        ]
        
        # Sample scraped data
        self.sample_scraped_data = [
            {
                'product_id': 'scraped_1',
                'name': 'Test Product 1',  # Similar to FakeStore product
                'price_usd': 30.99,
                'category': 'Other',
                'description': 'A similar test product',
                'source': 'webscraper_io',
                'extracted_at': '2025-01-01T00:00:00',
                'processed_at': '2025-01-01T00:01:00',
                'quality_score': 0.8,
                'image_url': 'http://example.com/image.jpg',
                'source_url': 'http://example.com/product',
                'price_text': '$30.99'
            },
            {
                'product_id': 'scraped_2',
                'name': 'Unique Scraped Product',
                'price_usd': 19.99,
                'category': 'Computers',
                'description': 'A unique scraped product',
                'source': 'webscraper_io',
                'extracted_at': '2025-01-01T00:00:00',
                'processed_at': '2025-01-01T00:01:00',
                'quality_score': 0.7,
                'image_url': 'http://example.com/image2.jpg',
                'source_url': 'http://example.com/product2',
                'price_text': '$19.99'
            }
        ]
    
    def test_normalize_fakestore_schema(self):
        """Test FakeStore schema normalization."""
        normalized = self.merger._normalize_fakestore_schema(self.sample_fakestore_data)
        
        self.assertEqual(len(normalized), 2)
        
        # Check first product
        product = normalized[0]
        self.assertEqual(product['product_id'], 'fakestore_1')
        self.assertEqual(product['name'], 'Test Product 1')
        self.assertEqual(product['price_usd'], 29.99)
        self.assertEqual(product['category'], 'Clothing')
        self.assertEqual(product['source'], 'fakestore_api')
        self.assertFalse(product['is_duplicate'])
        self.assertEqual(product['source_count'], 1)
        self.assertEqual(product['rating'], 4.5)
        self.assertEqual(product['rating_count'], 100)
    
    def test_normalize_scraped_schema(self):
        """Test scraped data schema normalization."""
        normalized = self.merger._normalize_scraped_schema(self.sample_scraped_data)
        
        self.assertEqual(len(normalized), 2)
        
        # Check first product
        product = normalized[0]
        self.assertEqual(product['product_id'], 'scraped_1')
        self.assertEqual(product['name'], 'Test Product 1')
        self.assertEqual(product['price_usd'], 30.99)
        self.assertEqual(product['category'], 'Electronics')  # Mapped from 'Other'
        self.assertEqual(product['source'], 'webscraper_io')
        self.assertFalse(product['is_duplicate'])
        self.assertEqual(product['source_count'], 1)
        self.assertEqual(product['image_url'], 'http://example.com/image.jpg')
        self.assertEqual(product['source_url'], 'http://example.com/product')
    
    def test_normalize_category(self):
        """Test category normalization."""
        self.assertEqual(self.merger._normalize_category('Computers'), 'Electronics')
        self.assertEqual(self.merger._normalize_category('Other'), 'Electronics')
        self.assertEqual(self.merger._normalize_category('Clothing'), 'Clothing')
    
    def test_normalize_text(self):
        """Test text normalization for similarity comparison."""
        text1 = "Test Product - Special Edition!"
        text2 = "test product special edition"
        
        normalized1 = self.merger._normalize_text(text1)
        normalized2 = self.merger._normalize_text(text2)
        
        self.assertEqual(normalized1, "test product special edition")
        self.assertEqual(normalized1, normalized2)
    
    def test_calculate_product_similarity(self):
        """Test product similarity calculation."""
        product1 = {
            'name': 'Test Product 1',
            'price_usd': 29.99
        }
        
        product2 = {
            'name': 'Test Product 1',
            'price_usd': 30.99
        }
        
        product3 = {
            'name': 'Completely Different Product',
            'price_usd': 100.00
        }
        
        # Similar products should have high similarity
        similarity_high = self.merger._calculate_product_similarity(product1, product2)
        self.assertGreater(similarity_high, 0.8)
        
        # Different products should have low similarity
        similarity_low = self.merger._calculate_product_similarity(product1, product3)
        self.assertLess(similarity_low, 0.5)
    
    def test_deduplicate_products(self):
        """Test product deduplication logic."""
        # Create products with one duplicate pair
        products = [
            {
                'product_id': 'fakestore_1',
                'name': 'Test Product',
                'price_usd': 29.99,
                'quality_score': 1.0,
                'source_count': 1,
                'is_duplicate': False,
                'duplicate_of': ''
            },
            {
                'product_id': 'scraped_1',
                'name': 'Test Product',
                'price_usd': 30.99,
                'quality_score': 0.8,
                'source_count': 1,
                'is_duplicate': False,
                'duplicate_of': ''
            },
            {
                'product_id': 'unique_1',
                'name': 'Unique Product',
                'price_usd': 49.99,
                'quality_score': 0.9,
                'source_count': 1,
                'is_duplicate': False,
                'duplicate_of': ''
            }
        ]
        
        deduplicated, duplicate_info = self.merger._deduplicate_products(products)
        
        # Should have 2 unique products (one duplicate removed)
        unique_products = [p for p in deduplicated if not p['is_duplicate']]
        self.assertEqual(len(unique_products), 2)
        
        # Should find 1 duplicate
        self.assertEqual(duplicate_info['duplicates_found'], 1)
        
        # The product with higher quality score should be kept
        kept_product = next(p for p in deduplicated if p['product_id'] == 'fakestore_1' and not p['is_duplicate'])
        self.assertEqual(kept_product['source_count'], 2)  # Should be incremented
    
    def test_merge_products(self):
        """Test complete product merge process."""
        merged_products, merge_report = self.merger.merge_products(
            self.sample_fakestore_data, 
            self.sample_scraped_data
        )
        
        # Check that we have products
        self.assertGreater(len(merged_products), 0)
        
        # Check merge report structure
        self.assertIn('merge_summary', merge_report)
        self.assertIn('deduplication_details', merge_report)
        self.assertIn('data_distribution', merge_report)
        self.assertIn('quality_metrics', merge_report)
        
        # Check input counts in report
        summary = merge_report['merge_summary']
        self.assertEqual(summary['input_sources']['fakestore_products'], 2)
        self.assertEqual(summary['input_sources']['scraped_products'], 2)
        self.assertEqual(summary['input_sources']['total_input_products'], 4)
        
        # Should have some unique products
        self.assertGreater(summary['output_results']['unique_products'], 0)


class TestUtilityFunctions(unittest.TestCase):
    """Test cases for utility functions."""
    
    def test_load_validated_data_csv(self):
        """Test loading data from CSV file."""
        # Create sample CSV data
        csv_data = """product_id,name,price_usd,category
1,Test Product,29.99,Clothing
2,Another Product,49.99,Electronics"""
        
        with patch('builtins.open', mock_open(read_data=csv_data)):
            with patch('pandas.read_csv') as mock_read_csv:
                # Mock pandas DataFrame
                mock_df = pd.DataFrame({
                    'product_id': ['1', '2'],
                    'name': ['Test Product', 'Another Product'],
                    'price_usd': [29.99, 49.99],
                    'category': ['Clothing', 'Electronics']
                })
                mock_read_csv.return_value = mock_df
                
                data = load_validated_data_csv('test.csv')
                
                self.assertEqual(len(data), 2)
                self.assertEqual(data[0]['product_id'], '1')
                self.assertEqual(data[0]['name'], 'Test Product')
    
    def test_save_merged_products_csv(self):
        """Test saving merged products to CSV."""
        sample_data = [
            {
                'product_id': 'test_1',
                'name': 'Test Product',
                'price_usd': 29.99,
                'category': 'Clothing',
                'is_duplicate': False
            }
        ]
        
        with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.csv') as temp_file:
            temp_path = temp_file.name
        
        try:
            save_merged_products_csv(sample_data, temp_path)
            
            # Verify file was created and contains data
            self.assertTrue(os.path.exists(temp_path))
            
            # Read back and verify content
            df = pd.read_csv(temp_path)
            self.assertEqual(len(df), 1)
            self.assertEqual(df.iloc[0]['product_id'], 'test_1')
            
        finally:
            # Clean up
            if os.path.exists(temp_path):
                os.unlink(temp_path)
    
    def test_save_merge_report(self):
        """Test saving merge report to JSON."""
        sample_report = {
            'merge_summary': {
                'total_products': 10,
                'unique_products': 8,
                'duplicates': 2
            },
            'generated_at': datetime.now().isoformat()
        }
        
        with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.json') as temp_file:
            temp_path = temp_file.name
        
        try:
            save_merge_report(sample_report, temp_path)
            
            # Verify file was created and contains data
            self.assertTrue(os.path.exists(temp_path))
            
            # Read back and verify content
            with open(temp_path, 'r') as f:
                loaded_report = json.load(f)
            
            self.assertEqual(loaded_report['merge_summary']['total_products'], 10)
            self.assertEqual(loaded_report['merge_summary']['unique_products'], 8)
            
        finally:
            # Clean up
            if os.path.exists(temp_path):
                os.unlink(temp_path)


if __name__ == '__main__':
    unittest.main()