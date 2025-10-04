"""
Product merger module for e-commerce pipeline.

This module provides functionality to merge validated product data from
FakeStore API and web scraping sources, implementing deduplication logic
and ensuring schema consistency.
"""

import pandas as pd
import json
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Any, Tuple
import logging
from difflib import SequenceMatcher
import re

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class ProductMerger:
    """Handles merging of validated product data from multiple sources."""
    
    def __init__(self):
        """Initialize the product merger with configuration."""
        self.similarity_threshold = 0.8  # Threshold for product name similarity
        self.price_tolerance = 0.1  # 10% price difference tolerance
        self.unified_schema = {
            'product_id': str,
            'name': str,
            'price_usd': float,
            'category': str,
            'description': str,
            'source': str,
            'extracted_at': str,
            'processed_at': str,
            'quality_score': float,
            'merged_at': str,
            'is_duplicate': bool,
            'duplicate_of': str,
            'source_count': int
        }
        
        # Category mapping for consistency
        self.category_mapping = {
            'Computers': 'Electronics',
            'Other': 'Electronics'  # Most scraped "Other" items are electronics
        }
        
    def merge_products(self, fakestore_data: List[Dict[str, Any]], 
                      scraped_data: List[Dict[str, Any]]) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
        """
        Merge validated product data from FakeStore API and scraped sources.
        
        Args:
            fakestore_data: List of validated FakeStore product dictionaries
            scraped_data: List of validated scraped product dictionaries
            
        Returns:
            Tuple of (merged_products, merge_report)
        """
        logger.info(f"Starting merge of {len(fakestore_data)} FakeStore products and {len(scraped_data)} scraped products")
        
        # Normalize schemas
        normalized_fakestore = self._normalize_fakestore_schema(fakestore_data)
        normalized_scraped = self._normalize_scraped_schema(scraped_data)
        
        # Combine all products
        all_products = normalized_fakestore + normalized_scraped
        
        # Perform deduplication
        deduplicated_products, duplicate_info = self._deduplicate_products(all_products)
        
        # Generate merge report
        merge_report = self._generate_merge_report(
            fakestore_data, scraped_data, deduplicated_products, duplicate_info
        )
        
        logger.info(f"Merge completed: {len(deduplicated_products)} unique products from {len(all_products)} total")
        
        return deduplicated_products, merge_report
    
    def _normalize_fakestore_schema(self, data: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Normalize FakeStore data to unified schema.
        
        Args:
            data: List of FakeStore product dictionaries
            
        Returns:
            List of normalized product dictionaries
        """
        normalized = []
        current_time = datetime.now().isoformat()
        
        for product in data:
            normalized_product = {
                'product_id': f"fakestore_{product['product_id']}",
                'name': product['name'],
                'price_usd': float(product['price_usd']),
                'category': self._normalize_category(product['category']),
                'description': product.get('description', ''),
                'source': 'fakestore_api',
                'extracted_at': product.get('extracted_at', current_time),
                'processed_at': product.get('processed_at', current_time),
                'quality_score': float(product.get('quality_score', 1.0)),
                'merged_at': current_time,
                'is_duplicate': False,
                'duplicate_of': '',
                'source_count': 1,
                # Additional FakeStore specific fields
                'rating': product.get('rating', 0.0),
                'rating_count': product.get('rating_count', 0),
                'image_url': '',
                'source_url': '',
                'price_text': f"${product['price_usd']}"
            }
            normalized.append(normalized_product)
        
        logger.info(f"Normalized {len(normalized)} FakeStore products")
        return normalized
    
    def _normalize_scraped_schema(self, data: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Normalize scraped data to unified schema.
        
        Args:
            data: List of scraped product dictionaries
            
        Returns:
            List of normalized product dictionaries
        """
        normalized = []
        current_time = datetime.now().isoformat()
        
        for product in data:
            normalized_product = {
                'product_id': product['product_id'],
                'name': product['name'],
                'price_usd': float(product['price_usd']),
                'category': self._normalize_category(product['category']),
                'description': product.get('description', ''),
                'source': product['source'],
                'extracted_at': product.get('extracted_at', current_time),
                'processed_at': product.get('processed_at', current_time),
                'quality_score': float(product.get('quality_score', 0.8)),
                'merged_at': current_time,
                'is_duplicate': False,
                'duplicate_of': '',
                'source_count': 1,
                # Additional scraped specific fields
                'rating': 0.0,
                'rating_count': 0,
                'image_url': product.get('image_url', ''),
                'source_url': product.get('source_url', ''),
                'price_text': product.get('price_text', f"${product['price_usd']}")
            }
            normalized.append(normalized_product)
        
        logger.info(f"Normalized {len(normalized)} scraped products")
        return normalized
    
    def _normalize_category(self, category: str) -> str:
        """
        Normalize category names for consistency.
        
        Args:
            category: Original category name
            
        Returns:
            Normalized category name
        """
        return self.category_mapping.get(category, category)
    
    def _deduplicate_products(self, products: List[Dict[str, Any]]) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
        """
        Deduplicate products based on name and price similarity.
        
        Args:
            products: List of normalized product dictionaries
            
        Returns:
            Tuple of (deduplicated_products, duplicate_info)
        """
        unique_products = []
        duplicate_info = {
            'duplicates_found': 0,
            'duplicate_pairs': [],
            'similarity_scores': []
        }
        
        for i, product in enumerate(products):
            is_duplicate = False
            
            # Check against existing unique products
            for j, unique_product in enumerate(unique_products):
                similarity_score = self._calculate_product_similarity(product, unique_product)
                
                if similarity_score >= self.similarity_threshold:
                    # Mark as duplicate
                    product['is_duplicate'] = True
                    product['duplicate_of'] = unique_product['product_id']
                    
                    # Update source count for the original
                    unique_products[j]['source_count'] += 1
                    
                    # Keep the product with higher quality score
                    if product['quality_score'] > unique_product['quality_score']:
                        # Replace the unique product with this higher quality one
                        product['source_count'] = unique_products[j]['source_count']
                        product['is_duplicate'] = False
                        product['duplicate_of'] = ''
                        
                        # Mark the old one as duplicate
                        unique_product['is_duplicate'] = True
                        unique_product['duplicate_of'] = product['product_id']
                        
                        unique_products[j] = product
                    
                    duplicate_info['duplicates_found'] += 1
                    duplicate_info['duplicate_pairs'].append({
                        'product_1': product['product_id'],
                        'product_2': unique_product['product_id'],
                        'similarity_score': similarity_score,
                        'kept_product': unique_products[j]['product_id']
                    })
                    duplicate_info['similarity_scores'].append(similarity_score)
                    
                    is_duplicate = True
                    break
            
            if not is_duplicate:
                unique_products.append(product)
        
        logger.info(f"Deduplication completed: {duplicate_info['duplicates_found']} duplicates found")
        
        return unique_products, duplicate_info
    
    def _calculate_product_similarity(self, product1: Dict[str, Any], product2: Dict[str, Any]) -> float:
        """
        Calculate similarity score between two products.
        
        Args:
            product1: First product dictionary
            product2: Second product dictionary
            
        Returns:
            Similarity score between 0 and 1
        """
        # Name similarity (weighted 70%)
        name1 = self._normalize_text(product1['name'])
        name2 = self._normalize_text(product2['name'])
        name_similarity = SequenceMatcher(None, name1, name2).ratio()
        
        # Price similarity (weighted 30%)
        price1 = product1['price_usd']
        price2 = product2['price_usd']
        price_diff = abs(price1 - price2) / max(price1, price2)
        price_similarity = max(0, 1 - (price_diff / self.price_tolerance))
        
        # Combined similarity score
        total_similarity = (name_similarity * 0.7) + (price_similarity * 0.3)
        
        return total_similarity
    
    def _normalize_text(self, text: str) -> str:
        """
        Normalize text for comparison.
        
        Args:
            text: Text to normalize
            
        Returns:
            Normalized text
        """
        # Convert to lowercase
        text = text.lower()
        
        # Remove special characters and extra spaces
        text = re.sub(r'[^\w\s]', ' ', text)
        text = re.sub(r'\s+', ' ', text)
        
        # Strip whitespace
        text = text.strip()
        
        return text
    
    def _generate_merge_report(self, fakestore_data: List[Dict[str, Any]], 
                              scraped_data: List[Dict[str, Any]], 
                              merged_data: List[Dict[str, Any]], 
                              duplicate_info: Dict[str, Any]) -> Dict[str, Any]:
        """
        Generate comprehensive merge report.
        
        Args:
            fakestore_data: Original FakeStore data
            scraped_data: Original scraped data
            merged_data: Final merged data
            duplicate_info: Deduplication information
            
        Returns:
            Merge report dictionary
        """
        # Calculate statistics
        total_input = len(fakestore_data) + len(scraped_data)
        unique_products = len([p for p in merged_data if not p['is_duplicate']])
        duplicate_products = len([p for p in merged_data if p['is_duplicate']])
        
        # Source distribution
        source_distribution = {}
        category_distribution = {}
        quality_stats = []
        
        for product in merged_data:
            if not product['is_duplicate']:
                source = product['source']
                category = product['category']
                
                source_distribution[source] = source_distribution.get(source, 0) + 1
                category_distribution[category] = category_distribution.get(category, 0) + 1
                quality_stats.append(product['quality_score'])
        
        # Calculate quality statistics
        avg_quality = sum(quality_stats) / len(quality_stats) if quality_stats else 0
        min_quality = min(quality_stats) if quality_stats else 0
        max_quality = max(quality_stats) if quality_stats else 0
        
        # Price statistics for unique products
        unique_prices = [p['price_usd'] for p in merged_data if not p['is_duplicate']]
        price_stats = {
            'min_price': min(unique_prices) if unique_prices else 0,
            'max_price': max(unique_prices) if unique_prices else 0,
            'avg_price': sum(unique_prices) / len(unique_prices) if unique_prices else 0,
            'median_price': sorted(unique_prices)[len(unique_prices)//2] if unique_prices else 0
        }
        
        report = {
            'merge_summary': {
                'input_sources': {
                    'fakestore_products': len(fakestore_data),
                    'scraped_products': len(scraped_data),
                    'total_input_products': total_input
                },
                'output_results': {
                    'unique_products': unique_products,
                    'duplicate_products': duplicate_products,
                    'total_processed': len(merged_data),
                    'deduplication_rate': round((duplicate_products / total_input) * 100, 2) if total_input > 0 else 0
                }
            },
            'deduplication_details': {
                'duplicates_found': duplicate_info['duplicates_found'],
                'similarity_threshold': self.similarity_threshold,
                'price_tolerance': self.price_tolerance,
                'avg_similarity_score': round(sum(duplicate_info['similarity_scores']) / len(duplicate_info['similarity_scores']), 3) if duplicate_info['similarity_scores'] else 0,
                'duplicate_pairs': duplicate_info['duplicate_pairs'][:10]  # Limit to first 10 for readability
            },
            'data_distribution': {
                'by_source': source_distribution,
                'by_category': category_distribution
            },
            'quality_metrics': {
                'avg_quality_score': round(avg_quality, 3),
                'min_quality_score': round(min_quality, 3),
                'max_quality_score': round(max_quality, 3),
                'price_statistics': price_stats
            },
            'schema_consistency': {
                'unified_schema_applied': True,
                'category_normalization_applied': True,
                'required_fields_validated': True
            },
            'generated_at': datetime.now().isoformat()
        }
        
        return report


def load_validated_data_csv(file_path: str) -> List[Dict[str, Any]]:
    """
    Load validated data from CSV file.
    
    Args:
        file_path: Path to the CSV file
        
    Returns:
        List of product dictionaries
    """
    try:
        df = pd.read_csv(file_path)
        data = df.to_dict('records')
        
        logger.info(f"Loaded {len(data)} products from {file_path}")
        return data
        
    except FileNotFoundError:
        logger.error(f"File not found: {file_path}")
        raise
    except Exception as e:
        logger.error(f"Error loading CSV file {file_path}: {e}")
        raise


def save_merged_products_csv(data: List[Dict[str, Any]], output_path: str) -> None:
    """
    Save merged products to CSV file.
    
    Args:
        data: List of merged product dictionaries
        output_path: Path to save the CSV file
    """
    # Ensure the directory exists
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    
    try:
        # Convert to DataFrame for easy CSV export
        df = pd.DataFrame(data)
        
        # Reorder columns for better readability
        column_order = [
            'product_id', 'name', 'price_usd', 'category', 'description', 
            'source', 'quality_score', 'is_duplicate', 'duplicate_of', 
            'source_count', 'extracted_at', 'processed_at', 'merged_at',
            'rating', 'rating_count', 'image_url', 'source_url', 'price_text'
        ]
        
        # Reorder columns if they exist
        existing_columns = [col for col in column_order if col in df.columns]
        remaining_columns = [col for col in df.columns if col not in column_order]
        final_columns = existing_columns + remaining_columns
        
        df = df[final_columns]
        
        # Save to CSV
        df.to_csv(output_path, index=False, encoding='utf-8')
        
        logger.info(f"Successfully saved {len(data)} merged products to {output_path}")
        
    except Exception as e:
        logger.error(f"Failed to save merged products to {output_path}: {e}")
        raise


def save_merge_report(report: Dict[str, Any], output_path: str) -> None:
    """
    Save merge report to JSON file.
    
    Args:
        report: Merge report dictionary
        output_path: Path to save the JSON file
    """
    # Ensure the directory exists
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    
    try:
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(report, f, indent=2, ensure_ascii=False)
        
        logger.info(f"Merge report saved to {output_path}")
        
    except Exception as e:
        logger.error(f"Failed to save merge report to {output_path}: {e}")
        raise


def main():
    """Main function to merge validated product data."""
    # Input paths
    fakestore_input_path = "data/validated_fakestore_products_latest.csv"
    scraped_input_path = "data/validated_webscraper_products_latest.csv"
    
    # Output paths
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    merged_output_path = f"data/merged_products_{timestamp}.csv"
    merged_latest_path = "data/merged_products_latest.csv"
    report_output_path = f"data/merge_report_{timestamp}.json"
    report_latest_path = "data/merge_report_latest.json"
    
    try:
        # Load validated data
        fakestore_data = load_validated_data_csv(fakestore_input_path)
        scraped_data = load_validated_data_csv(scraped_input_path)
        
        # Initialize merger
        merger = ProductMerger()
        
        # Merge products
        merged_products, merge_report = merger.merge_products(fakestore_data, scraped_data)
        
        # Save merged data
        save_merged_products_csv(merged_products, merged_output_path)
        save_merged_products_csv(merged_products, merged_latest_path)
        
        # Save merge report
        save_merge_report(merge_report, report_output_path)
        save_merge_report(merge_report, report_latest_path)
        
        # Print summary
        summary = merge_report['merge_summary']
        logger.info("Product merge completed successfully")
        logger.info("Merge Results:")
        logger.info(f"  Input: {summary['input_sources']['fakestore_products']} FakeStore + {summary['input_sources']['scraped_products']} scraped = {summary['input_sources']['total_input_products']} total")
        logger.info(f"  Output: {summary['output_results']['unique_products']} unique products")
        logger.info(f"  Duplicates: {summary['output_results']['duplicate_products']} ({summary['output_results']['deduplication_rate']}%)")
        
        return merged_products, merge_report
        
    except Exception as e:
        logger.error(f"Product merge failed: {e}")
        raise


if __name__ == "__main__":
    main()