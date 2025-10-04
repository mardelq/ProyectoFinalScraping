"""
Unit tests for data transformation module.
"""

import unittest
import json
import tempfile
import os
from datetime import datetime
from src.transform_data import DataTransformer, load_raw_data, save_cleaned_data_csv


class TestDataTransformer(unittest.TestCase):
    """Test cases for DataTransformer class."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.transformer = DataTransformer()
        
        # Sample test data
        self.sample_raw_data = [
            {
                "id": 1,
                "title": "Test Product 1",
                "price": 29.99,
                "category": "men's clothing",
                "description": "This is a test product description with enough text to be meaningful.",
                "source": "test_api",
                "extracted_at": "2025-10-03T21:00:00.000000",
                "rating": {"rate": 4.5, "count": 100}
            },
            {
                "id": 2,
                "title": "Test Product 2",
                "price": "invalid_price",  # Invalid price
                "category": "electronics",
                "description": "Another test product",
                "source": "test_api",
                "extracted_at": "2025-10-03T21:00:00.000000"
            },
            {
                "id": 3,
                "title": "",  # Missing title
                "price": 15.50,
                "category": "jewelery",
                "description": "Product with missing title",
                "source": "test_api",
                "extracted_at": "2025-10-03T21:00:00.000000"
            },
            {
                "id": 4,
                "title": "Valid Product",
                "price": 99.99,
                "category": "unknown_category",
                "description": "Product with unknown category that should map to Other",
                "source": "test_api",
                "extracted_at": "2025-10-03T21:00:00.000000",
                "rating": {"rate": 3.2, "count": 50}
            }
        ]
    
    def test_has_required_fields_valid(self):
        """Test _has_required_fields with valid product."""
        valid_product = self.sample_raw_data[0]
        self.assertTrue(self.transformer._has_required_fields(valid_product))
    
    def test_has_required_fields_invalid_price(self):
        """Test _has_required_fields with invalid price."""
        invalid_product = self.sample_raw_data[1]
        self.assertFalse(self.transformer._has_required_fields(invalid_product))
    
    def test_has_required_fields_missing_title(self):
        """Test _has_required_fields with missing title."""
        invalid_product = self.sample_raw_data[2]
        self.assertFalse(self.transformer._has_required_fields(invalid_product))
    
    def test_clean_text(self):
        """Test text cleaning functionality."""
        # Test normal text
        self.assertEqual(self.transformer._clean_text("  Normal text  "), "Normal text")
        
        # Test text with extra spaces
        self.assertEqual(self.transformer._clean_text("Text   with    spaces"), "Text with spaces")
        
        # Test empty string
        self.assertEqual(self.transformer._clean_text(""), "")
        
        # Test None input
        self.assertEqual(self.transformer._clean_text(None), "")
    
    def test_normalize_price(self):
        """Test price normalization."""
        # Test valid prices
        self.assertEqual(self.transformer._normalize_price(29.99), 29.99)
        self.assertEqual(self.transformer._normalize_price("15.50"), 15.50)
        self.assertEqual(self.transformer._normalize_price(100), 100.0)
        
        # Test invalid prices should raise exception
        with self.assertRaises(ValueError):
            self.transformer._normalize_price("invalid")
        
        with self.assertRaises(ValueError):
            self.transformer._normalize_price(-10)
        
        with self.assertRaises(ValueError):
            self.transformer._normalize_price(0)
    
    def test_standardize_category(self):
        """Test category standardization."""
        # Test known categories
        self.assertEqual(self.transformer._standardize_category("men's clothing"), "Clothing")
        self.assertEqual(self.transformer._standardize_category("women's clothing"), "Clothing")
        self.assertEqual(self.transformer._standardize_category("jewelery"), "Jewelry")
        self.assertEqual(self.transformer._standardize_category("electronics"), "Electronics")
        
        # Test unknown category
        self.assertEqual(self.transformer._standardize_category("unknown"), "Other")
        
        # Test case insensitive
        self.assertEqual(self.transformer._standardize_category("ELECTRONICS"), "Electronics")
        
        # Test None input
        self.assertEqual(self.transformer._standardize_category(None), "Other")
    
    def test_calculate_quality_score(self):
        """Test quality score calculation."""
        # High quality product
        high_quality = {
            'name': 'Great Product Name',
            'description': 'This is a detailed description with more than 20 characters',
            'price_usd': 50.0,
            'category': 'Electronics',
            'rating_count': 100
        }
        score = self.transformer._calculate_quality_score(high_quality)
        self.assertEqual(score, 1.0)  # Should get full score
        
        # Low quality product
        low_quality = {
            'name': 'Bad',
            'description': 'Short',
            'price_usd': 50000.0,  # Too expensive
            'category': 'Other',
            'rating_count': 0
        }
        score = self.transformer._calculate_quality_score(low_quality)
        self.assertEqual(score, 0.0)  # Should get no score
    
    def test_clean_data(self):
        """Test data cleaning process."""
        cleaned_data = self.transformer.clean_data(self.sample_raw_data)
        
        # Should only have 2 valid products (1 and 4)
        self.assertEqual(len(cleaned_data), 2)
        
        # Check first cleaned product
        first_product = cleaned_data[0]
        self.assertEqual(first_product['product_id'], '1')
        self.assertEqual(first_product['name'], 'Test Product 1')
        self.assertEqual(first_product['price_usd'], 29.99)
        self.assertEqual(first_product['category'], 'Clothing')
        self.assertEqual(first_product['rating'], 4.5)
        self.assertEqual(first_product['rating_count'], 100)
        
        # Check second cleaned product
        second_product = cleaned_data[1]
        self.assertEqual(second_product['product_id'], '4')
        self.assertEqual(second_product['category'], 'Other')  # Unknown category mapped to Other
    
    def test_remove_duplicates(self):
        """Test duplicate removal."""
        # Create data with duplicates
        duplicate_data = [
            {'name': 'Product A', 'price_usd': 10.0},
            {'name': 'Product B', 'price_usd': 20.0},
            {'name': 'product a', 'price_usd': 10.0},  # Duplicate (case insensitive)
            {'name': 'Product C', 'price_usd': 30.0}
        ]
        
        unique_data = self.transformer.remove_duplicates(duplicate_data)
        self.assertEqual(len(unique_data), 3)  # Should remove 1 duplicate
    
    def test_file_operations(self):
        """Test file loading and saving operations."""
        # Create temporary files for testing
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as temp_json:
            json.dump(self.sample_raw_data, temp_json)
            temp_json_path = temp_json.name
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as temp_csv:
            temp_csv_path = temp_csv.name
        
        try:
            # Test loading raw data
            loaded_data = load_raw_data(temp_json_path)
            self.assertEqual(len(loaded_data), 4)
            
            # Test transformation and saving
            cleaned_data = self.transformer.clean_data(loaded_data)
            save_cleaned_data_csv(cleaned_data, temp_csv_path)
            
            # Verify CSV file was created and has content
            self.assertTrue(os.path.exists(temp_csv_path))
            with open(temp_csv_path, 'r') as f:
                content = f.read()
                self.assertIn('product_id,name,price_usd', content)  # Check header
                
        finally:
            # Clean up temporary files
            os.unlink(temp_json_path)
            os.unlink(temp_csv_path)


if __name__ == '__main__':
    unittest.main()