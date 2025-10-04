"""
Tests for the scraped data validation module.
"""

import pytest
import json
import pandas as pd
from unittest.mock import patch, mock_open
from src.validate_scraped_data import (
    ScrapedDataValidator, 
    load_cleaned_scraped_data_csv, 
    save_scraped_validation_report,
    save_validated_scraped_data_csv
)


class TestScrapedDataValidator:
    """Test cases for ScrapedDataValidator class."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.validator = ScrapedDataValidator()
    
    def test_init(self):
        """Test validator initialization."""
        assert isinstance(self.validator.validation_rules, dict)
        assert 'required_fields' in self.validator.validation_rules
        assert 'webscraper_io' in self.validator.validation_rules['valid_sources']
        assert 'Computers' in self.validator.validation_rules['valid_categories']
    
    def test_validate_price_valid(self):
        """Test price validation with valid prices."""
        # Valid prices should return no errors
        assert self.validator._validate_price(29.99, 'test_id') == []
        assert self.validator._validate_price(100.0, 'test_id') == []
        assert self.validator._validate_price('49.95', 'test_id') == []
    
    def test_validate_price_invalid(self):
        """Test price validation with invalid prices."""
        # Zero price
        errors = self.validator._validate_price(0, 'test_id')
        assert len(errors) > 0
        assert any('must be greater than 0' in error['message'] for error in errors)
        
        # Negative price
        errors = self.validator._validate_price(-10, 'test_id')
        assert len(errors) > 0
        
        # Non-numeric price
        errors = self.validator._validate_price('invalid', 'test_id')
        assert len(errors) > 0
        assert any('not a valid number' in error['message'] for error in errors)
        
        # Price too high
        errors = self.validator._validate_price(100000, 'test_id')
        assert len(errors) > 0
        assert any('exceeds maximum threshold' in error['message'] for error in errors)
    
    def test_validate_category_valid(self):
        """Test category validation with valid categories."""
        assert self.validator._validate_category('Computers', 'test_id') == []
        assert self.validator._validate_category('Electronics', 'test_id') == []
        assert self.validator._validate_category('Other', 'test_id') == []
    
    def test_validate_category_invalid(self):
        """Test category validation with invalid categories."""
        # Invalid category
        errors = self.validator._validate_category('InvalidCategory', 'test_id')
        assert len(errors) > 0
        assert any('not in valid categories list' in error['message'] for error in errors)
        
        # Non-string category
        errors = self.validator._validate_category(123, 'test_id')
        assert len(errors) > 0
        assert any('must be a string' in error['message'] for error in errors)
    
    def test_validate_name_valid(self):
        """Test name validation with valid names."""
        assert self.validator._validate_name('Valid Product Name', 'test_id') == []
        assert self.validator._validate_name('AB', 'test_id') == []  # Minimum length
    
    def test_validate_name_invalid(self):
        """Test name validation with invalid names."""
        # Too short
        errors = self.validator._validate_name('A', 'test_id')
        assert len(errors) > 0
        assert any('too short' in error['message'] for error in errors)
        
        # Too long
        long_name = 'A' * 400
        errors = self.validator._validate_name(long_name, 'test_id')
        assert len(errors) > 0
        assert any('too long' in error['message'] for error in errors)
        
        # Non-string name
        errors = self.validator._validate_name(123, 'test_id')
        assert len(errors) > 0
        assert any('must be a string' in error['message'] for error in errors)
    
    def test_validate_source_valid(self):
        """Test source validation with valid sources."""
        assert self.validator._validate_source('webscraper_io', 'test_id') == []
    
    def test_validate_source_invalid(self):
        """Test source validation with invalid sources."""
        # Invalid source
        errors = self.validator._validate_source('invalid_source', 'test_id')
        assert len(errors) > 0
        assert any('not in valid sources list' in error['message'] for error in errors)
        
        # Non-string source
        errors = self.validator._validate_source(123, 'test_id')
        assert len(errors) > 0
        assert any('must be a string' in error['message'] for error in errors)
    
    def test_validate_quality_score_valid(self):
        """Test quality score validation with valid scores."""
        assert self.validator._validate_quality_score(0.5, 'test_id') == []
        assert self.validator._validate_quality_score(0.0, 'test_id') == []
        assert self.validator._validate_quality_score(1.0, 'test_id') == []
        assert self.validator._validate_quality_score('0.75', 'test_id') == []
    
    def test_validate_quality_score_invalid(self):
        """Test quality score validation with invalid scores."""
        # Below minimum
        errors = self.validator._validate_quality_score(-0.1, 'test_id')
        assert len(errors) > 0
        assert any('below minimum' in error['message'] for error in errors)
        
        # Above maximum
        errors = self.validator._validate_quality_score(1.5, 'test_id')
        assert len(errors) > 0
        assert any('exceeds maximum' in error['message'] for error in errors)
        
        # Non-numeric
        errors = self.validator._validate_quality_score('invalid', 'test_id')
        assert len(errors) > 0
        assert any('not a valid number' in error['message'] for error in errors)
    
    def test_validate_scraped_product_valid(self):
        """Test validation of a valid scraped product."""
        valid_product = {
            'product_id': 'scraped_001',
            'name': 'Test Product',
            'price_usd': 29.99,
            'category': 'Electronics',
            'source': 'webscraper_io',
            'description': 'Test description',
            'quality_score': 0.8
        }
        
        errors = self.validator._validate_scraped_product(valid_product, 0)
        assert len(errors) == 0
    
    def test_validate_scraped_product_invalid(self):
        """Test validation of an invalid scraped product."""
        invalid_product = {
            'product_id': 'scraped_001',
            'name': 'A',  # Too short
            'price_usd': 0,  # Invalid price
            'category': 'InvalidCategory',  # Invalid category
            'source': 'invalid_source',  # Invalid source
            'quality_score': 1.5  # Invalid quality score
        }
        
        errors = self.validator._validate_scraped_product(invalid_product, 0)
        assert len(errors) > 0
        
        # Check that we have errors for each invalid field
        error_fields = [error['field'] for error in errors]
        assert 'name' in error_fields
        assert 'price_usd' in error_fields
        assert 'category' in error_fields
        assert 'source' in error_fields
        assert 'quality_score' in error_fields
    
    def test_validate_scraped_data(self):
        """Test validation of multiple scraped products."""
        test_data = [
            {
                'product_id': 'scraped_001',
                'name': 'Valid Product 1',
                'price_usd': 29.99,
                'category': 'Electronics',
                'source': 'webscraper_io',
                'quality_score': 0.8
            },
            {
                'product_id': 'scraped_002',
                'name': 'A',  # Invalid - too short
                'price_usd': 0,  # Invalid - zero price
                'category': 'Electronics',
                'source': 'webscraper_io',
                'quality_score': 0.5
            },
            {
                'product_id': 'scraped_003',
                'name': 'Valid Product 2',
                'price_usd': 49.99,
                'category': 'Computers',
                'source': 'webscraper_io',
                'quality_score': 0.9
            }
        ]
        
        valid_products, report = self.validator.validate_scraped_data(test_data)
        
        # Should have 2 valid products (one invalid filtered out)
        assert len(valid_products) == 2
        assert report['validation_summary']['total_products'] == 3
        assert report['validation_summary']['valid_products'] == 2
        assert report['validation_summary']['invalid_products'] == 1
        assert report['validation_summary']['validation_pass_rate'] == 66.67
    
    def test_calculate_scraped_quality_metrics(self):
        """Test quality metrics calculation for scraped data."""
        test_data = [
            {
                'name': 'Product 1',
                'description': 'Description 1',
                'category': 'Electronics',
                'price_usd': 29.99,
                'quality_score': 0.8,
                'image_url': 'http://example.com/image1.jpg',
                'source_url': 'http://example.com/product1',
                'source': 'webscraper_io'
            },
            {
                'name': 'Product 2',
                'description': '',
                'category': 'Computers',
                'price_usd': 49.99,
                'quality_score': 0.6,
                'image_url': '',
                'source_url': 'http://example.com/product2',
                'source': 'webscraper_io'
            }
        ]
        
        metrics = self.validator._calculate_scraped_quality_metrics(test_data)
        
        assert 'completeness' in metrics
        assert 'price_statistics' in metrics
        assert 'category_distribution' in metrics
        assert 'source_distribution' in metrics
        assert 'quality_score_stats' in metrics
        assert 'scraped_data_specific' in metrics
        
        # Check specific metrics
        assert metrics['completeness']['name_completeness'] == 100.0
        assert metrics['completeness']['description_completeness'] == 50.0
        assert metrics['price_statistics']['min_price'] == 29.99
        assert metrics['price_statistics']['max_price'] == 49.99
        assert metrics['scraped_data_specific']['products_with_descriptions'] == 1
        assert metrics['scraped_data_specific']['products_with_images'] == 1


class TestScrapedDataLoading:
    """Test cases for scraped data loading and saving functions."""
    
    def test_load_cleaned_scraped_data_csv(self, tmp_path):
        """Test loading cleaned scraped data from CSV file."""
        # Create test data
        test_data = pd.DataFrame([
            {
                'product_id': 'scraped_001',
                'name': 'Test Product 1',
                'price_usd': 29.99,
                'category': 'Electronics',
                'source': 'webscraper_io'
            },
            {
                'product_id': 'scraped_002',
                'name': 'Test Product 2',
                'price_usd': 49.99,
                'category': 'Computers',
                'source': 'webscraper_io'
            }
        ])
        
        # Create test file
        test_file = tmp_path / "test_scraped_data.csv"
        test_data.to_csv(test_file, index=False)
        
        # Load data
        result = load_cleaned_scraped_data_csv(str(test_file))
        
        assert len(result) == 2
        assert result[0]['name'] == 'Test Product 1'
        assert result[1]['price_usd'] == 49.99
    
    def test_load_cleaned_scraped_data_csv_file_not_found(self):
        """Test loading from non-existent file."""
        with pytest.raises(FileNotFoundError):
            load_cleaned_scraped_data_csv("non_existent_file.csv")
    
    def test_save_scraped_validation_report(self, tmp_path):
        """Test saving scraped validation report to JSON."""
        test_report = {
            'validation_summary': {
                'total_products': 10,
                'valid_products': 8,
                'invalid_products': 2
            },
            'error_statistics': {
                'by_type': {'invalid_price': 2},
                'by_field': {'price_usd': 2}
            }
        }
        
        output_file = tmp_path / "test_report.json"
        
        # Save report
        save_scraped_validation_report(test_report, str(output_file))
        
        # Verify file was created and contains correct data
        assert output_file.exists()
        
        with open(output_file, 'r') as f:
            saved_report = json.load(f)
        
        assert saved_report['validation_summary']['total_products'] == 10
        assert saved_report['validation_summary']['valid_products'] == 8
    
    def test_save_validated_scraped_data_csv(self, tmp_path):
        """Test saving validated scraped data to CSV."""
        test_data = [
            {
                'product_id': 'scraped_001',
                'name': 'Test Product 1',
                'price_usd': 29.99,
                'category': 'Electronics',
                'source': 'webscraper_io'
            },
            {
                'product_id': 'scraped_002',
                'name': 'Test Product 2',
                'price_usd': 49.99,
                'category': 'Computers',
                'source': 'webscraper_io'
            }
        ]
        
        output_file = tmp_path / "test_validated_scraped.csv"
        
        # Save data
        save_validated_scraped_data_csv(test_data, str(output_file))
        
        # Verify file was created and contains correct data
        assert output_file.exists()
        
        df = pd.read_csv(output_file)
        assert len(df) == 2
        assert 'product_id' in df.columns
        assert 'name' in df.columns
        assert df.iloc[0]['name'] == 'Test Product 1'


@patch('src.validate_scraped_data.load_cleaned_scraped_data_csv')
@patch('src.validate_scraped_data.save_validated_scraped_data_csv')
@patch('src.validate_scraped_data.save_scraped_validation_report')
def test_main_function(mock_save_report, mock_save_data, mock_load):
    """Test the main function."""
    from src.validate_scraped_data import main
    
    # Mock cleaned data
    mock_cleaned_data = [
        {
            'product_id': 'scraped_001',
            'name': 'Test Product',
            'price_usd': 29.99,
            'category': 'Electronics',
            'source': 'webscraper_io',
            'quality_score': 0.8
        }
    ]
    mock_load.return_value = mock_cleaned_data
    
    # Run main function
    result_data, result_report = main()
    
    # Verify calls
    mock_load.assert_called_once()
    assert mock_save_data.call_count == 2  # Called twice (timestamped and latest)
    assert mock_save_report.call_count == 2  # Called twice (timestamped and latest)
    assert len(result_data) == 1
    assert 'validation_summary' in result_report


if __name__ == "__main__":
    pytest.main([__file__])