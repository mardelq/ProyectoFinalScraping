"""
Tests for the Webscraper.io scraper module.
"""

import pytest
import json
import os
from unittest.mock import Mock, patch, MagicMock
from bs4 import BeautifulSoup
from src.scrape_webscraper_io import WebscraperIOScraper, save_raw_scraped_data


class TestWebscraperIOScraper:
    """Test cases for WebscraperIOScraper class."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.scraper = WebscraperIOScraper()
    
    def test_init(self):
        """Test scraper initialization."""
        assert self.scraper.base_url == "https://webscraper.io/test-sites/e-commerce/allinone"
        assert self.scraper.delay_between_requests == 1
        assert 'User-Agent' in self.scraper.session.headers
    
    def test_extract_price_valid(self):
        """Test price extraction with valid price strings."""
        assert self.scraper._extract_price("$29.99") == 29.99
        assert self.scraper._extract_price("$1,299.00") == 1299.00
        assert self.scraper._extract_price("€45.50") == 45.50
        assert self.scraper._extract_price("123") == 123.0
    
    def test_extract_price_invalid(self):
        """Test price extraction with invalid price strings."""
        assert self.scraper._extract_price("") is None
        assert self.scraper._extract_price("No price") is None
        assert self.scraper._extract_price(None) is None
    
    @patch('src.scrape_webscraper_io.requests.Session.get')
    def test_make_request_success(self, mock_get):
        """Test successful HTTP request."""
        # Mock response
        mock_response = Mock()
        mock_response.content = b"<html><body>Test</body></html>"
        mock_response.raise_for_status.return_value = None
        mock_get.return_value = mock_response
        
        result = self.scraper._make_request("http://test.com")
        
        assert result is not None
        assert isinstance(result, BeautifulSoup)
        mock_get.assert_called_once()
    
    @patch('src.scrape_webscraper_io.requests.Session.get')
    def test_make_request_failure(self, mock_get):
        """Test failed HTTP request."""
        import requests
        mock_get.side_effect = requests.RequestException("Network error")
        
        result = self.scraper._make_request("http://test.com")
        
        assert result is None
    
    def test_scrape_product_details_with_mock_html(self):
        """Test product detail extraction with mock HTML."""
        mock_html = """
        <html>
            <body>
                <h1 class="page-header">Test Product</h1>
                <h4 class="price">$99.99</h4>
                <div class="description">This is a test product description.</div>
                <img class="img-responsive" src="/images/test.jpg" />
                <ol class="breadcrumb">
                    <li><a href="/">Home</a></li>
                    <li><a href="/category">Electronics</a></li>
                </ol>
            </body>
        </html>
        """
        
        with patch.object(self.scraper, '_make_request') as mock_request:
            mock_request.return_value = BeautifulSoup(mock_html, 'html.parser')
            
            result = self.scraper._scrape_product_details("http://test.com/product/1")
            
            assert result is not None
            assert result['name'] == 'Test Product'
            assert result['price'] == 99.99
            assert result['price_text'] == '$99.99'
            assert result['description'] == 'This is a test product description.'
            assert result['category'] == 'Electronics'
            assert result['source'] == 'webscraper_io'
            assert 'extracted_at' in result
    
    def test_get_product_urls_from_page_with_mock_html(self):
        """Test product URL extraction with mock HTML."""
        mock_html = """
        <html>
            <body>
                <div class="product-item">
                    <a href="/product/1">Product 1</a>
                </div>
                <div class="product-item">
                    <a href="/product/2">Product 2</a>
                </div>
                <a href="/category/electronics">Category Link</a>
            </body>
        </html>
        """
        
        with patch.object(self.scraper, '_make_request') as mock_request:
            mock_request.return_value = BeautifulSoup(mock_html, 'html.parser')
            
            result = self.scraper._get_product_urls_from_page("http://test.com")
            
            # Should find product URLs
            assert len(result) >= 2
            assert any('product/1' in url for url in result)
            assert any('product/2' in url for url in result)


class TestSaveRawScrapedData:
    """Test cases for save_raw_scraped_data function."""
    
    def test_save_raw_scraped_data(self, tmp_path):
        """Test saving scraped data to JSON file."""
        # Test data
        test_data = [
            {
                'name': 'Test Product 1',
                'price': 29.99,
                'category': 'Electronics',
                'source': 'webscraper_io'
            },
            {
                'name': 'Test Product 2', 
                'price': 49.99,
                'category': 'Computers',
                'source': 'webscraper_io'
            }
        ]
        
        # Test file path
        output_path = tmp_path / "test_scraped_products.json"
        
        # Save data
        save_raw_scraped_data(test_data, str(output_path))
        
        # Verify file was created and contains correct data
        assert output_path.exists()
        
        with open(output_path, 'r', encoding='utf-8') as f:
            saved_data = json.load(f)
        
        assert len(saved_data) == 2
        assert saved_data[0]['name'] == 'Test Product 1'
        assert saved_data[1]['price'] == 49.99
    
    def test_save_raw_scraped_data_creates_directory(self, tmp_path):
        """Test that save function creates directories if they don't exist."""
        # Test file path with non-existent directory
        output_path = tmp_path / "new_dir" / "test_scraped_products.json"
        
        test_data = [{'name': 'Test Product', 'price': 19.99}]
        
        # Save data
        save_raw_scraped_data(test_data, str(output_path))
        
        # Verify directory was created and file exists
        assert output_path.parent.exists()
        assert output_path.exists()


@patch('src.scrape_webscraper_io.WebscraperIOScraper.scrape_all_products')
@patch('src.scrape_webscraper_io.save_raw_scraped_data')
def test_main_function(mock_save, mock_scrape):
    """Test the main function."""
    from src.scrape_webscraper_io import main
    
    # Mock scraped data
    mock_products = [
        {'name': 'Product 1', 'price': 29.99, 'source': 'webscraper_io'},
        {'name': 'Product 2', 'price': 49.99, 'source': 'webscraper_io'}
    ]
    mock_scrape.return_value = mock_products
    
    # Run main function
    result = main()
    
    # Verify calls
    mock_scrape.assert_called_once()
    assert mock_save.call_count == 2  # Called twice (timestamped and latest)
    assert result == mock_products


if __name__ == "__main__":
    pytest.main([__file__])