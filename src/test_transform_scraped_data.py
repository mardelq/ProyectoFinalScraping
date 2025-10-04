"""
Tests for the scraped data transformation module.
"""

import pytest
import json
import pandas as pd
from unittest.mock import patch, mock_open
from src.transform_scraped_data import (
    ScrapedDataTransformer, 
    load_raw_scraped_data, 
    save_cleaned_scraped_data_csv
)


class TestScrapedDataTransformer:
    """Test cases for ScrapedDataTransformer class."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.transformer = ScrapedDataTransformer()
    
    def test_init(self):
        """Test transformer initialization."""
        assert isinstance(self.transformer.category_mapping, dict)
        assert "computers" in self.transformer.category_mapping
        assert self.transformer.category_mapping["computers"] == "Computers"
    
    def test_has_required_fields_valid(self):
        """Test required fields validation with valid product."""
        valid_product = {
            'name': 'Test Product',
            'price': 29.99,
            'source': 'webscraper_io'
        }
        
        assert self.transformer._has_required_fields(valid_product) is True
    
    def test_has_required_fields_invalid(self):
        """Test required fields validation with invalid products."""
        # Missing name
        invalid_product1 = {
            'price': 29.99,
            'source': 'webscraper_io'
        }
        assert self.transformer._has_required_fields(invalid_product1) is False
        
        # Invalid price
        invalid_product2 = {
            'name': 'Test Product',
            'price': 0,
            'source': 'webscraper_io'
        }
        assert self.transformer._has_required_fields(invalid_product2) is False
        
        # Non-numeric price
        invalid_product3 = {
            'name': 'Test Product',
            'price': 'invalid',
            'source': 'webscraper_io'
        }
        assert self.transformer._has_required_fields(invalid_product3) is False
    
    def test_extract_product_id_from_url(self):
        """Test product ID extraction from URL."""
        url = "https://webscraper.io/test-sites/e-commerce/allinone/product/123"
        result = self.transformer._extract_product_id(url, 0)
        assert result == "scraped_123"
    
    def test_extract_product_id_fallback(self):
        """Test product ID extraction fallback to index."""
        url = "https://example.com/invalid"
        result = self.transformer._extract_product_id(url, 5)
        assert result == "scraped_006"
    
    def test_enhance_product_name_with_description(self):
        """Test product name enhancement using description."""
        product = {
            'name': 'Unknown',
            'description': '16GB RAM, Intel Core i7',
            'category': 'Computers'
        }
        
        result = self.transformer._enhance_product_name(product)
        assert result == "16GB RAM"
    
    def test_enhance_product_name_with_category(self):
        """Test product name enhancement using category."""
        product = {
            'name': '',
            'description': '',
            'category': 'Computers'
        }
        
        result = self.transformer._enhance_product_name(product)
        assert result == "Computers Product"
    
    def test_enhance_product_name_fallback(self):
        """Test product name enhancement fallback."""
        product = {
            'name': '',
            'description': '',
            'category': 'Unknown'
        }
        
        result = self.transformer._enhance_product_name(product)
        assert result == "Product"
    
    def test_clean_text(self):
        """Test text cleaning functionality."""
        # Test whitespace normalization
        assert self.transformer._clean_text("  multiple   spaces  ") == "multiple spaces"
        
        # Test empty string
        assert self.transformer._clean_text("") == ""
        
        # Test None input
        assert self.transformer._clean_text(None) == ""
        
        # Test non-string input
        assert self.transformer._clean_text(123) == "123"
    
    def test_normalize_price_valid(self):
        """Test price normalization with valid inputs."""
        assert self.transformer._normalize_price(29.99) == 29.99
        assert self.transformer._normalize_price("49.95") == 49.95
        assert self.transformer._normalize_price(100) == 100.0
    
    def test_normalize_price_invalid(self):
        """Test price normalization with invalid inputs."""
        with pytest.raises(ValueError):
            self.transformer._normalize_price(0)
        
        with pytest.raises(ValueError):
            self.transformer._normalize_price(-10)
        
        with pytest.raises(ValueError):
            self.transformer._normalize_price("invalid")
    
    def test_standardize_category(self):
        """Test category standardization."""
        assert self.transformer._standardize_category("computers") == "Computers"
        assert self.transformer._standardize_category("PHONES") == "Electronics"
        assert self.transformer._standardize_category("unknown_category") == "Other"
        assert self.transformer._standardize_category(None) == "Other"
    
    def test_calculate_quality_score(self):
        """Test quality score calculation."""
        high_quality_product = {
            'name': 'High Quality Product Name',
            'description': 'Detailed product description with specifications',
            'price_usd': 299.99,
            'category': 'Electronics',
            'image_url': 'https://example.com/image.jpg'
        }
        
        score = self.transformer._calculate_quality_score(high_quality_product)
        assert score == 1.0  # Perfect score
        
        low_quality_product = {
            'name': 'Product',
            'description': '',
            'price_usd': 50000,  # Too expensive
            'category': 'Other',
            'image_url': ''
        }
        
        score = self.transformer._calculate_quality_score(low_quality_product)
        assert score < 0.5  # Low score
    
    def test_clean_scraped_product(self):
        """Test individual product cleaning."""
        raw_product = {
            'name': 'Test Product',
            'price': 99.99,
            'price_text': '$99.99',
            'description': 'Test description',
            'category': 'computers',
            'image_url': 'https://example.com/image.jpg',
            'url': 'https://webscraper.io/test-sites/e-commerce/allinone/product/123',
            'source': 'webscraper_io',
            'extracted_at': '2023-01-01T00:00:00'
        }
        
        result = self.transformer._clean_scraped_product(raw_product, 0)
        
        assert result is not None
        assert result['product_id'] == 'scraped_123'
        assert result['name'] == 'Test Product'
        assert result['price_usd'] == 99.99
        assert result['category'] == 'Computers'
        assert result['source'] == 'webscraper_io'
        assert 'processed_at' in result
        assert 'quality_score' in result
    
    def test_clean_scraped_data(self):
        """Test cleaning of multiple scraped products."""
        raw_data = [
            {
                'name': 'Valid Product',
                'price': 29.99,
                'source': 'webscraper_io',
                'description': 'Valid description'
            },
            {
                'name': 'Invalid Product',
                'price': 0,  # Invalid price
                'source': 'webscraper_io'
            },
            {
                'name': 'Another Valid Product',
                'price': 49.99,
                'source': 'webscraper_io'
            }
        ]
        
        result = self.transformer.clean_scraped_data(raw_data)
        
        # Should have 2 valid products (invalid one filtered out)
        assert len(result) == 2
        assert all('product_id' in product for product in result)
        assert all('quality_score' in product for product in result)
    
    def test_remove_duplicates(self):
        """Test duplicate removal."""
        data_with_duplicates = [
            {
                'name': 'Product A',
                'price_usd': 29.99,
                'description': 'Description A'
            },
            {
                'name': 'Product B',
                'price_usd': 49.99,
                'description': 'Description B'
            },
            {
                'name': 'product a',  # Duplicate (case insensitive)
                'price_usd': 29.99,
                'description': 'Description A'
            }
        ]
        
        result = self.transformer.remove_duplicates(data_with_duplicates)
        
        # Should have 2 unique products
        assert len(result) == 2


class TestScrapedDataLoading:
    """Test cases for data loading and saving functions."""
    
    def test_load_raw_scraped_data(self, tmp_path):
        """Test loading raw scraped data from JSON file."""
        # Create test data
        test_data = [
            {
                'name': 'Test Product 1',
                'price': 29.99,
                'source': 'webscraper_io'
            },
            {
                'name': 'Test Product 2',
                'price': 49.99,
                'source': 'webscraper_io'
            }
        ]
        
        # Create test file
        test_file = tmp_path / "test_scraped_data.json"
        with open(test_file, 'w') as f:
            json.dump(test_data, f)
        
        # Load data
        result = load_raw_scraped_data(str(test_file))
        
        assert len(result) == 2
        assert result[0]['name'] == 'Test Product 1'
        assert result[1]['price'] == 49.99
    
    def test_load_raw_scraped_data_file_not_found(self):
        """Test loading from non-existent file."""
        with pytest.raises(FileNotFoundError):
            load_raw_scraped_data("non_existent_file.json")
    
    def test_save_cleaned_scraped_data_csv(self, tmp_path):
        """Test saving cleaned scraped data to CSV."""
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
        
        output_file = tmp_path / "test_cleaned_scraped.csv"
        
        # Save data
        save_cleaned_scraped_data_csv(test_data, str(output_file))
        
        # Verify file was created and contains correct data
        assert output_file.exists()
        
        df = pd.read_csv(output_file)
        assert len(df) == 2
        assert 'product_id' in df.columns
        assert 'name' in df.columns
        assert df.iloc[0]['name'] == 'Test Product 1'


@patch('src.transform_scraped_data.load_raw_scraped_data')
@patch('src.transform_scraped_data.save_cleaned_scraped_data_csv')
def test_main_function(mock_save, mock_load):
    """Test the main function."""
    from src.transform_scraped_data import main
    
    # Mock raw data
    mock_raw_data = [
        {
            'name': 'Test Product',
            'price': 29.99,
            'source': 'webscraper_io',
            'description': 'Test description'
        }
    ]
    mock_load.return_value = mock_raw_data
    
    # Run main function
    result = main()
    
    # Verify calls
    mock_load.assert_called_once()
    assert mock_save.call_count == 2  # Called twice (timestamped and latest)
    assert len(result) == 1


if __name__ == "__main__":
    pytest.main([__file__])