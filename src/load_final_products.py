"""
Final product loading module for e-commerce pipeline.

This module provides functionality to load the final merged dataset,
generate comprehensive reports, and export data with data dictionary.
"""

import pandas as pd
import json
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Any, Tuple
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class FinalProductLoader:
    """Handles loading and final processing of merged product data."""
    
    def __init__(self):
        """Initialize the final product loader."""
        self.data_dictionary = {
            'product_id': {
                'description': 'Unique identifier for the product',
                'type': 'string',
                'source': 'Generated from original source IDs'
            },
            'name': {
                'description': 'Product name/title',
                'type': 'string',
                'source': 'Original product data'
            },
            'price_usd': {
                'description': 'Product price in USD',
                'type': 'float',
                'source': 'Normalized from original prices'
            },
            'category': {
                'description': 'Standardized product category',
                'type': 'string',
                'source': 'Mapped from original categories'
            },
            'description': {
                'description': 'Product description',
                'type': 'string',
                'source': 'Original product data'
            },
            'source': {
                'description': 'Data source (fakestore_api or webscraper_io)',
                'type': 'string',
                'source': 'Pipeline metadata'
            },
            'quality_score': {
                'description': 'Data quality score (0.0 to 1.0)',
                'type': 'float',
                'source': 'Calculated during transformation'
            },
            'is_duplicate': {
                'description': 'Whether this product is a duplicate',
                'type': 'boolean',
                'source': 'Calculated during merge process'
            },
            'duplicate_of': {
                'description': 'ID of the original product if this is a duplicate',
                'type': 'string',
                'source': 'Calculated during merge process'
            },
            'source_count': {
                'description': 'Number of sources this product appears in',
                'type': 'integer',
                'source': 'Calculated during merge process'
            },
            'extracted_at': {
                'description': 'Timestamp when data was extracted',
                'type': 'datetime',
                'source': 'Pipeline metadata'
            },
            'processed_at': {
                'description': 'Timestamp when data was processed',
                'type': 'datetime',
                'source': 'Pipeline metadata'
            },
            'merged_at': {
                'description': 'Timestamp when data was merged',
                'type': 'datetime',
                'source': 'Pipeline metadata'
            },
            'rating': {
                'description': 'Product rating (FakeStore products only)',
                'type': 'float',
                'source': 'FakeStore API'
            },
            'rating_count': {
                'description': 'Number of ratings (FakeStore products only)',
                'type': 'integer',
                'source': 'FakeStore API'
            },
            'image_url': {
                'description': 'Product image URL (scraped products only)',
                'type': 'string',
                'source': 'Web scraping'
            },
            'source_url': {
                'description': 'Original product page URL (scraped products only)',
                'type': 'string',
                'source': 'Web scraping'
            },
            'price_text': {
                'description': 'Original price text as found in source',
                'type': 'string',
                'source': 'Original product data'
            }
        }
    
    def load_final_products(self, merged_data_path: str) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
        """
        Load and process the final merged dataset.
        
        Args:
            merged_data_path: Path to the merged products CSV file
            
        Returns:
            Tuple of (final_products, load_report)
        """
        logger.info(f"Loading final merged dataset from {merged_data_path}")
        
        try:
            # Load merged data
            merged_products = self._load_merged_data(merged_data_path)
            
            # Filter to unique products only (exclude duplicates)
            unique_products = [p for p in merged_products if not p.get('is_duplicate', False)]
            
            # Generate comprehensive load report
            load_report = self._generate_load_report(merged_products, unique_products)
            
            logger.info(f"Final dataset loaded: {len(unique_products)} unique products from {len(merged_products)} total")
            
            return unique_products, load_report
            
        except Exception as e:
            logger.error(f"Failed to load final products: {e}")
            raise
    
    def _load_merged_data(self, file_path: str) -> List[Dict[str, Any]]:
        """
        Load merged data from CSV file.
        
        Args:
            file_path: Path to the merged CSV file
            
        Returns:
            List of merged product dictionaries
        """
        try:
            df = pd.read_csv(file_path)
            
            # Convert boolean columns
            if 'is_duplicate' in df.columns:
                df['is_duplicate'] = df['is_duplicate'].fillna(False).astype(bool)
            
            # Convert to dictionary records
            data = df.to_dict('records')
            
            logger.info(f"Loaded {len(data)} merged products from {file_path}")
            return data
            
        except FileNotFoundError:
            logger.error(f"Merged data file not found: {file_path}")
            raise
        except Exception as e:
            logger.error(f"Error loading merged data from {file_path}: {e}")
            raise
    
    def _generate_load_report(self, merged_products: List[Dict[str, Any]], 
                             unique_products: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Generate comprehensive load report.
        
        Args:
            merged_products: All merged products (including duplicates)
            unique_products: Unique products only
            
        Returns:
            Load report dictionary
        """
        # Basic statistics
        total_merged = len(merged_products)
        total_unique = len(unique_products)
        total_duplicates = total_merged - total_unique
        
        # Source distribution
        source_distribution = {}
        category_distribution = {}
        quality_stats = []
        price_stats = []
        
        for product in unique_products:
            source = product.get('source', 'unknown')
            category = product.get('category', 'unknown')
            quality_score = product.get('quality_score', 0)
            price = product.get('price_usd', 0)
            
            source_distribution[source] = source_distribution.get(source, 0) + 1
            category_distribution[category] = category_distribution.get(category, 0) + 1
            
            if quality_score > 0:
                quality_stats.append(quality_score)
            if price > 0:
                price_stats.append(price)
        
        # Calculate statistics
        avg_quality = sum(quality_stats) / len(quality_stats) if quality_stats else 0
        min_quality = min(quality_stats) if quality_stats else 0
        max_quality = max(quality_stats) if quality_stats else 0
        
        avg_price = sum(price_stats) / len(price_stats) if price_stats else 0
        min_price = min(price_stats) if price_stats else 0
        max_price = max(price_stats) if price_stats else 0
        median_price = sorted(price_stats)[len(price_stats)//2] if price_stats else 0
        
        # Data completeness analysis
        completeness_stats = self._analyze_data_completeness(unique_products)
        
        # Multi-source products
        multi_source_products = [p for p in unique_products if p.get('source_count', 1) > 1]
        
        report = {
            'load_summary': {
                'total_merged_products': total_merged,
                'unique_products_loaded': total_unique,
                'duplicate_products_excluded': total_duplicates,
                'multi_source_products': len(multi_source_products),
                'load_timestamp': datetime.now().isoformat()
            },
            'data_distribution': {
                'by_source': source_distribution,
                'by_category': category_distribution
            },
            'quality_metrics': {
                'quality_scores': {
                    'average': round(avg_quality, 3),
                    'minimum': round(min_quality, 3),
                    'maximum': round(max_quality, 3)
                },
                'price_statistics': {
                    'average': round(avg_price, 2),
                    'minimum': round(min_price, 2),
                    'maximum': round(max_price, 2),
                    'median': round(median_price, 2)
                }
            },
            'data_completeness': completeness_stats,
            'pipeline_metadata': {
                'data_dictionary_fields': len(self.data_dictionary),
                'schema_version': '1.0',
                'pipeline_stage': 'final_load'
            },
            'generated_at': datetime.now().isoformat()
        }
        
        return report
    
    def _analyze_data_completeness(self, products: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Analyze data completeness for the final dataset.
        
        Args:
            products: List of unique product dictionaries
            
        Returns:
            Completeness analysis dictionary
        """
        if not products:
            return {}
        
        df = pd.DataFrame(products)
        total_products = len(df)
        
        completeness = {}
        
        # Check completeness for key fields
        key_fields = ['name', 'description', 'category', 'price_usd']
        
        for field in key_fields:
            if field in df.columns:
                non_null_count = df[field].notna().sum()
                non_empty_count = (df[field].notna() & (df[field] != '')).sum()
                completeness[field] = {
                    'non_null_percentage': round((non_null_count / total_products) * 100, 2),
                    'non_empty_percentage': round((non_empty_count / total_products) * 100, 2)
                }
        
        # Check optional fields
        optional_fields = ['rating', 'rating_count', 'image_url', 'source_url']
        
        for field in optional_fields:
            if field in df.columns:
                non_null_count = df[field].notna().sum()
                non_empty_count = (df[field].notna() & (df[field] != '')).sum()
                completeness[f'{field}_optional'] = {
                    'non_null_percentage': round((non_null_count / total_products) * 100, 2),
                    'non_empty_percentage': round((non_empty_count / total_products) * 100, 2)
                }
        
        return completeness
    
    def export_final_dataset(self, products: List[Dict[str, Any]], output_dir: str) -> Dict[str, str]:
        """
        Export final dataset with data dictionary and metadata.
        
        Args:
            products: List of final product dictionaries
            output_dir: Directory to save output files
            
        Returns:
            Dictionary of output file paths
        """
        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        # File paths
        final_csv_path = output_path / f"final_products_{timestamp}.csv"
        final_latest_path = output_path / "final_products_latest.csv"
        data_dict_path = output_path / f"data_dictionary_{timestamp}.json"
        data_dict_latest_path = output_path / "data_dictionary_latest.json"
        
        try:
            # Export final products CSV
            df = pd.DataFrame(products)
            
            # Reorder columns for better readability
            column_order = [
                'product_id', 'name', 'price_usd', 'category', 'description', 
                'source', 'quality_score', 'source_count', 'extracted_at', 
                'processed_at', 'merged_at', 'rating', 'rating_count', 
                'image_url', 'source_url', 'price_text'
            ]
            
            existing_columns = [col for col in column_order if col in df.columns]
            remaining_columns = [col for col in df.columns if col not in column_order]
            final_columns = existing_columns + remaining_columns
            
            df = df[final_columns]
            
            # Save CSV files
            df.to_csv(final_csv_path, index=False, encoding='utf-8')
            df.to_csv(final_latest_path, index=False, encoding='utf-8')
            
            # Create enhanced data dictionary with statistics
            enhanced_data_dict = {
                'metadata': {
                    'dataset_name': 'E-commerce Products Final Dataset',
                    'description': 'Merged and deduplicated product data from FakeStore API and web scraping',
                    'version': '1.0',
                    'total_records': len(products),
                    'generated_at': datetime.now().isoformat(),
                    'sources': ['fakestore_api', 'webscraper_io']
                },
                'schema': self.data_dictionary,
                'statistics': {
                    'total_products': len(products),
                    'columns': len(df.columns),
                    'data_types': df.dtypes.astype(str).to_dict(),
                    'null_counts': df.isnull().sum().to_dict()
                }
            }
            
            # Save data dictionary files
            with open(data_dict_path, 'w', encoding='utf-8') as f:
                json.dump(enhanced_data_dict, f, indent=2, ensure_ascii=False)
            
            with open(data_dict_latest_path, 'w', encoding='utf-8') as f:
                json.dump(enhanced_data_dict, f, indent=2, ensure_ascii=False)
            
            logger.info(f"Final dataset exported successfully:")
            logger.info(f"  Products CSV: {final_csv_path}")
            logger.info(f"  Data Dictionary: {data_dict_path}")
            
            return {
                'final_csv': str(final_csv_path),
                'final_csv_latest': str(final_latest_path),
                'data_dictionary': str(data_dict_path),
                'data_dictionary_latest': str(data_dict_latest_path)
            }
            
        except Exception as e:
            logger.error(f"Failed to export final dataset: {e}")
            raise


def save_load_report(report: Dict[str, Any], output_path: str) -> None:
    """
    Save load report to JSON file.
    
    Args:
        report: Load report dictionary
        output_path: Path to save the JSON file
    """
    # Ensure the directory exists
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    
    try:
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(report, f, indent=2, ensure_ascii=False)
        
        logger.info(f"Load report saved to {output_path}")
        
    except Exception as e:
        logger.error(f"Failed to save load report to {output_path}: {e}")
        raise


def main():
    """Main function to load final merged products."""
    # Input path
    merged_input_path = "data/merged_products_latest.csv"
    
    # Output paths
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    load_report_path = f"data/final_load_report_{timestamp}.json"
    load_report_latest_path = "data/final_load_report_latest.json"
    
    try:
        # Initialize loader
        loader = FinalProductLoader()
        
        # Load final products
        final_products, load_report = loader.load_final_products(merged_input_path)
        
        # Export final dataset with data dictionary
        export_paths = loader.export_final_dataset(final_products, "data")
        
        # Save load report
        save_load_report(load_report, load_report_path)
        save_load_report(load_report, load_report_latest_path)
        
        # Print comprehensive summary
        summary = load_report['load_summary']
        logger.info("Final product loading completed successfully")
        logger.info("Load Results:")
        logger.info(f"  Total merged products processed: {summary['total_merged_products']}")
        logger.info(f"  Unique products loaded: {summary['unique_products_loaded']}")
        logger.info(f"  Duplicate products excluded: {summary['duplicate_products_excluded']}")
        logger.info(f"  Multi-source products: {summary['multi_source_products']}")
        
        logger.info("Output Files:")
        for file_type, file_path in export_paths.items():
            logger.info(f"  {file_type}: {file_path}")
        
        return final_products, load_report, export_paths
        
    except Exception as e:
        logger.error(f"Final product loading failed: {e}")
        raise


if __name__ == "__main__":
    main()