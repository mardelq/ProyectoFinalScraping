"""
Webscraper.io test site data extraction module.

This module provides functionality to scrape product data from the Webscraper.io
test site and save it as raw JSON data for further processing.
"""

import json
import requests
from bs4 import BeautifulSoup
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Any, Optional
import logging
import time
import re
from urllib.parse import urljoin, urlparse

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class WebscraperIOScraper:
    """Scraper for the Webscraper.io test site."""
    
    def __init__(self, base_url: str = "https://webscraper.io/test-sites/e-commerce/allinone"):
        """
        Initialize the Webscraper.io scraper.
        
        Args:
            base_url: Base URL for the test site
        """
        self.base_url = base_url
        self.session = requests.Session()
        # Set headers to mimic a real browser
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Accept-Encoding': 'gzip, deflate',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
        })
        self.session.timeout = 30
        self.delay_between_requests = 1  # Be respectful with delays
        
    def _make_request(self, url: str) -> Optional[BeautifulSoup]:
        """
        Make a request to the given URL and return BeautifulSoup object.
        
        Args:
            url: URL to scrape
            
        Returns:
            BeautifulSoup object or None if request fails
        """
        try:
            logger.info(f"Scraping URL: {url}")
            response = self.session.get(url)
            response.raise_for_status()
            
            # Add delay to be respectful
            time.sleep(self.delay_between_requests)
            
            return BeautifulSoup(response.content, 'html.parser')
            
        except requests.RequestException as e:
            logger.error(f"Failed to scrape {url}: {e}")
            return None
    
    def _extract_price(self, price_text: str) -> Optional[float]:
        """
        Extract numeric price from price text.
        
        Args:
            price_text: Raw price text (e.g., "$29.99")
            
        Returns:
            Numeric price or None if extraction fails
        """
        if not price_text:
            return None
            
        # Remove currency symbols and extract numbers
        price_match = re.search(r'[\d,]+\.?\d*', price_text.replace(',', ''))
        if price_match:
            try:
                return float(price_match.group())
            except ValueError:
                return None
        return None
    
    def _scrape_product_details(self, product_url: str) -> Optional[Dict[str, Any]]:
        """
        Scrape detailed product information from product page.
        
        Args:
            product_url: URL of the product page
            
        Returns:
            Product details dictionary or None if scraping fails
        """
        soup = self._make_request(product_url)
        if not soup:
            return None
        
        try:
            # Extract product details
            product = {}
            
            # Product name - try multiple selectors
            name_elem = (soup.find('h1', class_='page-header') or 
                        soup.find('h1') or 
                        soup.find('h2', class_='title') or
                        soup.find('h3', class_='title') or
                        soup.find('div', class_='title'))
            
            if name_elem:
                product['name'] = name_elem.get_text(strip=True)
            else:
                # Try to extract from title tag
                title_elem = soup.find('title')
                if title_elem:
                    title_text = title_elem.get_text(strip=True)
                    # Remove common suffixes
                    title_text = title_text.replace(' - Web Scraper', '').replace(' | Web Scraper', '')
                    product['name'] = title_text if title_text else 'Unknown'
                else:
                    product['name'] = 'Unknown'
            
            # Price - try multiple selectors
            price_elem = (soup.find('h4', class_='price') or 
                         soup.find('span', class_='price') or
                         soup.find('div', class_='price') or
                         soup.find('p', class_='price'))
            
            if price_elem:
                price_text = price_elem.get_text(strip=True)
            else:
                # Look for any element containing price pattern
                price_pattern = soup.find(text=re.compile(r'\$\d+\.?\d*'))
                price_text = price_pattern.strip() if price_pattern else ''
            
            product['price'] = self._extract_price(price_text)
            product['price_text'] = price_text
            
            # Description - try multiple selectors
            desc_elem = (soup.find('div', class_='description') or 
                        soup.find('p', class_='description') or
                        soup.find('div', class_='product-description') or
                        soup.find('div', class_='details'))
            
            product['description'] = desc_elem.get_text(strip=True) if desc_elem else ''
            
            # Image URL - try multiple selectors
            img_elem = (soup.find('img', class_='img-responsive') or 
                       soup.find('img', class_='product-image') or
                       soup.find('img', src=True))
            
            if img_elem and img_elem.get('src'):
                product['image_url'] = urljoin(product_url, img_elem['src'])
            else:
                product['image_url'] = ''
            
            # Category - try multiple approaches
            category = 'Unknown'
            
            # Try breadcrumb first
            breadcrumb = soup.find('ol', class_='breadcrumb')
            if breadcrumb:
                category_links = breadcrumb.find_all('a')
                if len(category_links) > 1:  # Skip "Home"
                    category = category_links[-1].get_text(strip=True)
            
            # If no breadcrumb, try to extract from URL
            if category == 'Unknown':
                if 'computer' in product_url.lower():
                    category = 'Computers'
                elif 'phone' in product_url.lower():
                    category = 'Phones'
                elif 'laptop' in product_url.lower():
                    category = 'Laptops'
                elif 'tablet' in product_url.lower():
                    category = 'Tablets'
            
            product['category'] = category
            
            # Product URL
            product['url'] = product_url
            
            # Add metadata
            product['source'] = 'webscraper_io'
            product['extracted_at'] = datetime.now().isoformat()
            
            return product
            
        except Exception as e:
            logger.error(f"Failed to extract product details from {product_url}: {e}")
            return None
    
    def _get_category_urls(self) -> List[str]:
        """
        Get all category URLs from the main page.
        
        Returns:
            List of category URLs
        """
        soup = self._make_request(self.base_url)
        if not soup:
            return []
        
        category_urls = []
        
        # Find category links in the navigation
        nav_links = soup.find_all('a', href=True)
        for link in nav_links:
            href = link['href']
            # Look for category links (typically contain 'category' in the URL)
            if 'category' in href.lower() or any(cat in href.lower() for cat in ['computers', 'phones', 'laptops']):
                full_url = urljoin(self.base_url, href)
                if full_url not in category_urls:
                    category_urls.append(full_url)
        
        # If no specific category links found, try to find product listing pages
        if not category_urls:
            # Look for any links that might lead to product listings
            for link in nav_links:
                href = link['href']
                if href.startswith('/test-sites/e-commerce/allinone/'):
                    full_url = urljoin(self.base_url, href)
                    if full_url != self.base_url and full_url not in category_urls:
                        category_urls.append(full_url)
        
        logger.info(f"Found {len(category_urls)} category URLs")
        return category_urls
    
    def _get_product_urls_from_page(self, page_url: str) -> List[str]:
        """
        Extract product URLs from a category or listing page.
        
        Args:
            page_url: URL of the page to scrape
            
        Returns:
            List of product URLs
        """
        soup = self._make_request(page_url)
        if not soup:
            return []
        
        product_urls = set()  # Use set to avoid duplicates
        
        # Look for product links - common patterns
        product_links = soup.find_all('a', href=True)
        for link in product_links:
            href = link['href']
            full_url = urljoin(page_url, href)
            
            # Look for product detail page patterns
            if ('/product/' in full_url or 
                'product' in href.lower() and href.count('/') >= 2):
                product_urls.add(full_url)
        
        # Alternative: look for links within product containers
        product_containers = soup.find_all(['div', 'article', 'li'], 
                                         class_=re.compile(r'product|item|card'))
        for container in product_containers:
            links = container.find_all('a', href=True)
            for link in links:
                href = link['href']
                full_url = urljoin(page_url, href)
                if '/product/' in full_url:
                    product_urls.add(full_url)
        
        # Convert back to list
        product_urls = list(product_urls)
        logger.info(f"Found {len(product_urls)} product URLs on {page_url}")
        return product_urls
    
    def scrape_all_products(self) -> List[Dict[str, Any]]:
        """
        Scrape all products from the Webscraper.io test site.
        
        Returns:
            List of product dictionaries
        """
        all_products = []
        
        try:
            # Start with the main page to find products
            logger.info("Starting to scrape Webscraper.io test site")
            
            # Get product URLs from main page and category pages
            all_product_urls = set()
            
            # First, try to get products from the main page
            main_page_products = self._get_product_urls_from_page(self.base_url)
            all_product_urls.update(main_page_products)
            
            # Then get category URLs and scrape them
            category_urls = self._get_category_urls()
            for category_url in category_urls:
                category_products = self._get_product_urls_from_page(category_url)
                all_product_urls.update(category_products)
            
            # If we still don't have many products, try some common patterns
            if len(all_product_urls) < 5:
                # Try some common product page patterns
                common_patterns = [
                    f"{self.base_url}/computers",
                    f"{self.base_url}/laptops", 
                    f"{self.base_url}/phones",
                    f"{self.base_url}/tablets"
                ]
                
                for pattern_url in common_patterns:
                    pattern_products = self._get_product_urls_from_page(pattern_url)
                    all_product_urls.update(pattern_products)
            
            logger.info(f"Found {len(all_product_urls)} unique product URLs to scrape")
            
            # Scrape each product
            for i, product_url in enumerate(all_product_urls, 1):
                logger.info(f"Scraping product {i}/{len(all_product_urls)}: {product_url}")
                
                product_data = self._scrape_product_details(product_url)
                if product_data:
                    all_products.append(product_data)
                else:
                    logger.warning(f"Failed to scrape product: {product_url}")
            
            logger.info(f"Successfully scraped {len(all_products)} products")
            return all_products
            
        except Exception as e:
            logger.error(f"Error during scraping: {e}")
            return all_products  # Return what we have so far


def save_raw_scraped_data(data: List[Dict[str, Any]], output_path: str) -> None:
    """
    Save raw scraped product data to JSON file.
    
    Args:
        data: List of product dictionaries
        output_path: Path to save the JSON file
    """
    # Ensure the directory exists
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    
    try:
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        
        logger.info(f"Successfully saved {len(data)} scraped products to {output_path}")
        
    except IOError as e:
        logger.error(f"Failed to save scraped data to {output_path}: {e}")
        raise


def main():
    """Main function to scrape Webscraper.io test site data."""
    # Initialize scraper
    scraper = WebscraperIOScraper()
    
    try:
        # Scrape all products
        products = scraper.scrape_all_products()
        
        if not products:
            logger.warning("No products were scraped")
            return []
        
        # Generate output filename with timestamp
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_path = f"data/raw_webscraper_products_{timestamp}.json"
        
        # Save raw scraped data
        save_raw_scraped_data(products, output_path)
        
        # Also save as latest for consistent reference
        latest_path = "data/raw_webscraper_products_latest.json"
        save_raw_scraped_data(products, latest_path)
        
        logger.info("Webscraper.io data extraction completed successfully")
        return products
        
    except Exception as e:
        logger.error(f"Scraping failed: {e}")
        raise


if __name__ == "__main__":
    main()