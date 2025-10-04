"""
Test module for final product loading functionality.

This module contains unit tests for the FinalProductLoader class and related functions.
"""

import unittest
from unittest.mock import patch, mock_open
import pandas as pd
from datetime import datetime
import json
import tempfile
import os

from load_final_products import (
    FinalProductLoader,
    save_load_report
)


class TestFinalProductLoader(unittest.TestCase):
    """Test cases for FinalProductLoader class."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.loader = FinalProductLoader()
        
        # Sample merged data
        self.sample_merged_data = [
            {
                'product_id': 'fakestore_1',
                'name': 'Test Product 1',
                'price_usd': 29.99,
                'category': 'Clothing',
                'description': 'A test product',
                'source': 'fakestore_api',
                'quality_score': 1.0,
                'is_duplicate': False,
                'duplicate_of': '',
                'source_count': 1,
                'extracted_at': '2025-01-01T00:00:00',
                'processed_at': '2025-01-01T00:01:00',
                'merged_at': '2025-01-01T00:02:00',
                'rating': 4.5,
                'rating_count': 100,
                'image_url': '',
                'source_url': '',
                'price_text': '$29.99'
            },
            {
                'product_id': 'scraped_1',
                'name': 'Test Product 2',
                'price_usd': 49.99,
                'category': 'Electronics',
                'description': 'Another test product',
                'source': 'webscraper_io',
                'quality_score': 0.8,
                'is_duplicate': False,
                'duplicate_of': '',
                'source_count': 1,
                'extracted_at': '2025-01-01T00:00:00',
                'processed_at': '2025-01-01T00:01:00',
                'merged_at': '2025-01-01T00:02:00',
                'rating': 0.0,
                'rating_count': 0,
                'image_url': 'http://example.com/image.jpg',
                'source_url': 'http://example.com/product',
                'price_text': '$49.99'
            },
            {
                'product_id': 'duplicate_1',
                'name': 'Duplicate Product',
                'price_usd': 19.99,
                'category': 'Books',
                'description': 'A duplicate product',
                'source': 'fakestore_api',
                'quality_score': 0.9,
                'is_duplicate': True,
                'duplicate_of': 'fakestore_1',
                'source_count': 1,
                'extracted_at': '2025-01-01T00:00:00',
                'processed_at': '2025-01-01T00:01:00',
                'merged_at': '2025-01-01T00:02:00',
                'rating': 3.5,
                'rating_count': 25,
                'image_url': '',
                'source_url': '',
                'price_text': '$19.99'
            }
        ]
    
    def test_data_dictionary_structure(self):
        """Test that data dictionary has proper structure."""
        data_dict = self.loader.data_dictionary
        
        # Check that all expected fields are present
        expected_fields = [
            'product_id', 'name', 'price_usd', 'category', 'description',
            'source', 'quality_score', 'is_duplicate', 'duplicate_of',
            'source_count', 'extracted_at', 'processed_at', 'merged_at'
        ]
        
        for field in expected_fields:
            self.assertIn(field, data_dict)
            self.assertIn('description', data_dict[field])
            self.assertIn('type', data_dict[field])
            self.assertIn('source', data_dict[field])
    
    def test_load_merged_data(self):
        """Test loading merged data from CSV."""
        # Create sample CSV data
        csv_data = """product_id,name,price_usd,category,is_duplicate
fakestore_1,Test Product,29.99,Clothing,False
scraped_1,Another Product,49.99,Electronics,False
duplicate_1,Duplicate,19.99,Books,True"""
        
        with patch('pandas.read_csv') as mock_read_csv:
            # Mock pandas DataFrame
            mock_df = pd.DataFrame({
                'product_id': ['fakestore_1', 'scraped_1', 'duplicate_1'],
                'name': ['Test Product', 'Another Product', 'Duplicate'],
                'price_usd': [29.99, 49.99, 19.99],
                'category': ['Clothing', 'Electronics', 'Books'],
                'is_duplicate': [False, False, True]
            })
            mock_read_csv.return_value = mock_df
            
            data = self.loader._load_merged_data('test.csv')
            
            self.assertEqual(len(data), 3)
            self.assertEqual(data[0]['product_id'], 'fakestore_1')
            self.assertFalse(data[0]['is_duplicate'])
            self.assertTrue(data[2]['is_duplicate'])
    
    def test_analyze_data_completeness(self):
        """Test data completeness analysis."""
        completeness = self.loader._analyze_data_completeness(self.sample_merged_data)
        
        # Check that completeness analysis is generated
        self.assertIn('name', completeness)
        self.assertIn('description', completeness)
        self.assertIn('category', completeness)
        self.assertIn('price_usd', completeness)
        
        # Check structure of completeness data
        for field in ['name', 'description', 'category', 'price_usd']:
            self.assertIn('non_null_percentage', completeness[field])
            self.assertIn('non_empty_percentage', completeness[field])
            
            # All test data should be complete
            self.assertEqual(completeness[field]['non_null_percentage'], 100.0)
            self.assertEqual(completeness[field]['non_empty_percentage'], 100.0)
    
    def test_generate_load_report(self):
        """Test load report generation."""
        # Filter unique products
        unique_products = [p for p in self.sample_merged_data if not p.get('is_duplicate', False)]
        
        report = self.loader._generate_load_report(self.sample_merged_data, unique_products)
        
        # Check report structure
        self.assertIn('load_summary', report)
        self.assertIn('data_distribution', report)
        self.assertIn('quality_metrics', report)
        self.assertIn('data_completeness', report)
        self.assertIn('pipeline_metadata', report)
        
        # Check load summary
        summary = report['load_summary']
        self.assertEqual(summary['total_merged_products'], 3)
        self.assertEqual(summary['unique_products_loaded'], 2)
        self.assertEqual(summary['duplicate_products_excluded'], 1)
        
        # Check data distribution
        distribution = report['data_distribution']
        self.assertIn('by_source', distribution)
        self.assertIn('by_category', distribution)
        
        # Check that sources are counted correctly
        self.assertEqual(distribution['by_source']['fakestore_api'], 1)
        self.assertEqual(distribution['by_source']['webscraper_io'], 1)
    
    def test_load_final_products(self):
        """Test complete final products loading process."""
        with patch.object(self.loader, '_load_merged_data') as mock_load:
            mock_load.return_value = self.sample_merged_data
            
            final_products, load_report = self.loader.load_final_products('test.csv')
            
            # Should only return unique products (not duplicates)
            self.assertEqual(len(final_products), 2)
            
            # Check that duplicates are filtered out
            product_ids = [p['product_id'] for p in final_products]
            self.assertIn('fakestore_1', product_ids)
            self.assertIn('scraped_1', product_ids)
            self.assertNotIn('duplicate_1', product_ids)
            
            # Check load report
            self.assertIn('load_summary', load_report)
            summary = load_report['load_summary']
            self.assertEqual(summary['unique_products_loaded'], 2)
            self.assertEqual(summary['duplicate_products_excluded'], 1)
    
    def test_export_final_dataset(self):
        """Test final dataset export functionality."""
        # Filter to unique products only
        unique_products = [p for p in self.sample_merged_data if not p.get('is_duplicate', False)]
        
        with tempfile.TemporaryDirectory() as temp_dir:
            export_paths = self.loader.export_final_dataset(unique_products, temp_dir)
            
            # Check that all expected files are created
            expected_files = ['final_csv', 'final_csv_latest', 'data_dictionary', 'data_dictionary_latest']
            for file_type in expected_files:
                self.assertIn(file_type, export_paths)
                self.assertTrue(os.path.exists(export_paths[file_type]))
            
            # Verify CSV content
            df = pd.read_csv(export_paths['final_csv_latest'])
            self.assertEqual(len(df), 2)
            self.assertIn('product_id', df.columns)
            self.assertIn('name', df.columns)
            
            # Verify data dictionary content
            with open(export_paths['data_dictionary_latest'], 'r') as f:
                data_dict = json.load(f)
            
            self.assertIn('metadata', data_dict)
            self.assertIn('schema', data_dict)
            self.assertIn('statistics', data_dict)
            
            # Check metadata
            metadata = data_dict['metadata']
            self.assertEqual(metadata['total_records'], 2)
            self.assertIn('fakestore_api', metadata['sources'])
            self.assertIn('webscraper_io', metadata['sources'])


class TestUtilityFunctions(unittest.TestCase):
    """Test cases for utility functions."""
    
    def test_save_load_report(self):
        """Test saving load report to JSON."""
        sample_report = {
            'load_summary': {
                'unique_products_loaded': 10,
                'duplicate_products_excluded': 2
            },
            'generated_at': datetime.now().isoformat()
        }
        
        with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.json') as temp_file:
            temp_path = temp_file.name
        
        try:
            save_load_report(sample_report, temp_path)
            
            # Verify file was created and contains data
            self.assertTrue(os.path.exists(temp_path))
            
            # Read back and verify content
            with open(temp_path, 'r') as f:
                loaded_report = json.load(f)
            
            self.assertEqual(loaded_report['load_summary']['unique_products_loaded'], 10)
            self.assertEqual(loaded_report['load_summary']['duplicate_products_excluded'], 2)
            
        finally:
            # Clean up
            if os.path.exists(temp_path):
                os.unlink(temp_path)


if __name__ == '__main__':
    unittest.main()