"""
Unit tests for the data validation module.
"""

import unittest
import tempfile
import json
import os
from unittest.mock import patch, mock_open
from src.validate_data import DataValidator, load_cleaned_data_csv, save_validation_report


class TestDataValidator(unittest.TestCase):
    """Test cases for DataValidator class."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.validator = DataValidator()
        
        # Sample valid product data
        self.valid_product = {
            'product_id': '1',
            'name': 'Test Product',
            'price_usd': 29.99,
            'category': 'Electronics',
            'description': 'A test product description',
            'source': 'test',
            'quality_score': 0.8
        }
        
        # Sample invalid product data
        self.invalid_product = {
            'product_id': '2',
            'name': '',  # Invalid: empty name
            'price_usd': -10.0,  # Invalid: negative price
            'category': 'InvalidCategory',  # Invalid: not in valid categories
            'description': 'Test description'
        }
    
    def test_validate_valid_product(self):
        """Test validation of a valid product."""
        errors = self.validator._validate_product(self.valid_product, 0)
        self.assertEqual(len(errors), 0, "Valid product should have no validation errors")
    
    def test_validate_invalid_product(self):
        """Test validation of an invalid product."""
        errors = self.validator._validate_product(self.invalid_product, 0)
        self.assertGreater(len(errors), 0, "Invalid product should have validation errors")
        
        # Check specific error types
        error_types = [error['error_type'] for error in errors]
        self.assertIn('missing_required_field', error_types, "Should detect missing required field")
        self.assertIn('invalid_value', error_types, "Should detect invalid price")
    
    def test_validate_price_positive(self):
        """Test price validation for positive values."""
        errors = self.validator._validate_price(29.99, 'test_id')
        self.assertEqual(len(errors), 0, "Valid positive price should pass validation")
    
    def test_validate_price_negative(self):
        """Test price validation for negative values."""
        errors = self.validator._validate_price(-10.0, 'test_id')
        self.assertGreaterEqual(len(errors), 1, "Negative price should fail validation")
        error_types = [error['error_type'] for error in errors]
        self.assertIn('invalid_value', error_types, "Should detect invalid negative price")
    
    def test_validate_price_zero(self):
        """Test price validation for zero value."""
        errors = self.validator._validate_price(0.0, 'test_id')
        self.assertGreaterEqual(len(errors), 1, "Zero price should fail validation")
        error_types = [error['error_type'] for error in errors]
        self.assertIn('invalid_value', error_types, "Should detect invalid zero price")
    
    def test_validate_price_non_numeric(self):
        """Test price validation for non-numeric values."""
        errors = self.validator._validate_price('invalid', 'test_id')
        self.assertEqual(len(errors), 1, "Non-numeric price should fail validation")
        self.assertEqual(errors[0]['error_type'], 'invalid_type')
    
    def test_validate_category_valid(self):
        """Test category validation for valid categories."""
        for category in self.validator.validation_rules['valid_categories']:
            errors = self.validator._validate_category(category, 'test_id')
            self.assertEqual(len(errors), 0, f"Valid category '{category}' should pass validation")
    
    def test_validate_category_invalid(self):
        """Test category validation for invalid categories."""
        errors = self.validator._validate_category('InvalidCategory', 'test_id')
        self.assertEqual(len(errors), 1, "Invalid category should fail validation")
        self.assertEqual(errors[0]['error_type'], 'invalid_value')
    
    def test_validate_name_valid(self):
        """Test name validation for valid names."""
        errors = self.validator._validate_name('Valid Product Name', 'test_id')
        self.assertEqual(len(errors), 0, "Valid name should pass validation")
    
    def test_validate_name_too_short(self):
        """Test name validation for names that are too short."""
        errors = self.validator._validate_name('AB', 'test_id')
        self.assertEqual(len(errors), 1, "Short name should fail validation")
        self.assertEqual(errors[0]['error_type'], 'too_short')
    
    def test_validate_name_too_long(self):
        """Test name validation for names that are too long."""
        long_name = 'A' * 250  # Exceeds max length
        errors = self.validator._validate_name(long_name, 'test_id')
        self.assertEqual(len(errors), 1, "Long name should fail validation")
        self.assertEqual(errors[0]['error_type'], 'too_long')
    
    def test_validate_data_mixed(self):
        """Test validation of mixed valid and invalid data."""
        test_data = [self.valid_product, self.invalid_product]
        
        valid_products, report = self.validator.validate_data(test_data)
        
        # Should have 1 valid product
        self.assertEqual(len(valid_products), 1, "Should have 1 valid product")
        self.assertEqual(valid_products[0]['product_id'], '1', "Valid product should be the first one")
        
        # Check report structure
        self.assertIn('validation_summary', report)
        self.assertIn('error_statistics', report)
        self.assertIn('quality_metrics', report)
        
        # Check summary values
        summary = report['validation_summary']
        self.assertEqual(summary['total_products'], 2)
        self.assertEqual(summary['valid_products'], 1)
        self.assertEqual(summary['invalid_products'], 1)
        self.assertEqual(summary['validation_pass_rate'], 50.0)
    
    def test_validate_data_empty(self):
        """Test validation of empty dataset."""
        valid_products, report = self.validator.validate_data([])
        
        self.assertEqual(len(valid_products), 0, "Empty dataset should return no valid products")
        self.assertEqual(report['validation_summary']['total_products'], 0)
        self.assertEqual(report['validation_summary']['validation_pass_rate'], 0)
    
    def test_validate_data_all_valid(self):
        """Test validation of all valid data."""
        test_data = [self.valid_product.copy() for _ in range(3)]
        # Make each product unique
        for i, product in enumerate(test_data):
            product['product_id'] = str(i + 1)
        
        valid_products, report = self.validator.validate_data(test_data)
        
        self.assertEqual(len(valid_products), 3, "All products should be valid")
        self.assertEqual(report['validation_summary']['validation_pass_rate'], 100.0)
        self.assertEqual(report['validation_summary']['total_errors'], 0)


class TestValidationUtilities(unittest.TestCase):
    """Test cases for validation utility functions."""
    
    def test_save_validation_report(self):
        """Test saving validation report to file."""
        test_report = {
            'validation_summary': {
                'total_products': 10,
                'valid_products': 8,
                'invalid_products': 2
            },
            'generated_at': '2025-10-03T12:00:00'
        }
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as tmp_file:
            tmp_path = tmp_file.name
        
        try:
            save_validation_report(test_report, tmp_path)
            
            # Verify file was created and contains correct data
            self.assertTrue(os.path.exists(tmp_path), "Report file should be created")
            
            with open(tmp_path, 'r') as f:
                loaded_report = json.load(f)
            
            self.assertEqual(loaded_report['validation_summary']['total_products'], 10)
            self.assertEqual(loaded_report['validation_summary']['valid_products'], 8)
            
        finally:
            # Clean up
            if os.path.exists(tmp_path):
                os.unlink(tmp_path)
    
    @patch('pandas.read_csv')
    def test_load_cleaned_data_csv(self, mock_read_csv):
        """Test loading cleaned data from CSV."""
        # Mock pandas DataFrame
        mock_df = unittest.mock.MagicMock()
        mock_df.to_dict.return_value = [
            {'product_id': '1', 'name': 'Test Product', 'price_usd': 29.99}
        ]
        mock_read_csv.return_value = mock_df
        
        result = load_cleaned_data_csv('test_file.csv')
        
        mock_read_csv.assert_called_once_with('test_file.csv')
        mock_df.to_dict.assert_called_once_with('records')
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]['product_id'], '1')


if __name__ == '__main__':
    # Run the tests
    unittest.main(verbosity=2)