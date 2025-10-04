"""
Scraped data validation module for e-commerce pipeline.

This module provides functionality to validate cleaned scraped product data
and generate data quality reports.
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


class ScrapedDataValidator:
    """Handles scraped data validation and quality reporting."""
    
    def __init__(self):
        """Initialize the scraped data validator with validation rules."""
        self.validation_rules = {
            'required_fields': ['product_id', 'name', 'price_usd', 'category', 'source'],
            'price_min': 0.01,
            'price_max': 50000.0,
            'valid_categories': ['Computers', 'Electronics', 'Clothing', 'Books', 
                               'Home & Garden', 'Sports & Outdoors', 'Toys & Games',
                               'Beauty & Personal Care', 'Automotive', 'Other'],
            'min_name_length': 2,  # More lenient for scraped data
            'max_name_length': 300,
            'valid_sources': ['webscraper_io'],
            'min_quality_score': 0.0,
            'max_quality_score': 1.0
        }
        
    def validate_scraped_data(self, data: List[Dict[str, Any]]) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
        """
        Validate cleaned scraped product data and generate validation report.
        
        Args:
            data: List of cleaned scraped product dictionaries
            
        Returns:
            Tuple of (valid_products, validation_report)
        """
        logger.info(f"Starting validation of {len(data)} scraped products")
        
        valid_products = []
        validation_errors = []
        
        for i, product in enumerate(data):
            errors = self._validate_scraped_product(product, i)
            
            if errors:
                validation_errors.extend(errors)
                logger.warning(f"Scraped product {product.get('product_id', 'unknown')} failed validation: {len(errors)} errors")
            else:
                valid_products.append(product)
        
        # Generate validation report
        report = self._generate_validation_report(data, valid_products, validation_errors)
        
        logger.info(f"Scraped data validation completed: {len(valid_products)}/{len(data)} products passed")
        
        return valid_products, report
    
    def _validate_scraped_product(self, product: Dict[str, Any], index: int) -> List[Dict[str, str]]:
        """
        Validate individual scraped product against all rules.
        
        Args:
            product: Scraped product dictionary to validate
            index: Product index in the dataset
            
        Returns:
            List of validation error dictionaries
        """
        errors = []
        
        # Check required fields
        for field in self.validation_rules['required_fields']:
            if field not in product or product[field] is None or product[field] == '':
                errors.append({
                    'product_id': product.get('product_id', f'scraped_index_{index}'),
                    'field': field,
                    'error_type': 'missing_required_field',
                    'message': f'Required field "{field}" is missing or empty'
                })
        
        # Validate price
        if 'price_usd' in product:
            price_errors = self._validate_price(product['price_usd'], product.get('product_id', f'scraped_index_{index}'))
            errors.extend(price_errors)
        
        # Validate category
        if 'category' in product:
            category_errors = self._validate_category(product['category'], product.get('product_id', f'scraped_index_{index}'))
            errors.extend(category_errors)
        
        # Validate name
        if 'name' in product:
            name_errors = self._validate_name(product['name'], product.get('product_id', f'scraped_index_{index}'))
            errors.extend(name_errors)
        
        # Validate source
        if 'source' in product:
            source_errors = self._validate_source(product['source'], product.get('product_id', f'scraped_index_{index}'))
            errors.extend(source_errors)
        
        # Validate quality score if present
        if 'quality_score' in product:
            quality_errors = self._validate_quality_score(product['quality_score'], product.get('product_id', f'scraped_index_{index}'))
            errors.extend(quality_errors)
        
        return errors
    
    def _validate_price(self, price: Any, product_id: str) -> List[Dict[str, str]]:
        """
        Validate price field.
        
        Args:
            price: Price value to validate
            product_id: Product identifier for error reporting
            
        Returns:
            List of validation error dictionaries
        """
        errors = []
        
        # Check if price is numeric
        try:
            price_float = float(price)
        except (ValueError, TypeError):
            errors.append({
                'product_id': product_id,
                'field': 'price_usd',
                'error_type': 'invalid_type',
                'message': f'Price "{price}" is not a valid number'
            })
            return errors
        
        # Check if price is positive
        if price_float <= 0:
            errors.append({
                'product_id': product_id,
                'field': 'price_usd',
                'error_type': 'invalid_value',
                'message': f'Price {price_float} must be greater than 0'
            })
        
        # Check price range
        if price_float < self.validation_rules['price_min']:
            errors.append({
                'product_id': product_id,
                'field': 'price_usd',
                'error_type': 'out_of_range',
                'message': f'Price {price_float} is below minimum threshold of {self.validation_rules["price_min"]}'
            })
        
        if price_float > self.validation_rules['price_max']:
            errors.append({
                'product_id': product_id,
                'field': 'price_usd',
                'error_type': 'out_of_range',
                'message': f'Price {price_float} exceeds maximum threshold of {self.validation_rules["price_max"]}'
            })
        
        return errors
    
    def _validate_category(self, category: str, product_id: str) -> List[Dict[str, str]]:
        """
        Validate category field.
        
        Args:
            category: Category value to validate
            product_id: Product identifier for error reporting
            
        Returns:
            List of validation error dictionaries
        """
        errors = []
        
        if not isinstance(category, str):
            errors.append({
                'product_id': product_id,
                'field': 'category',
                'error_type': 'invalid_type',
                'message': f'Category "{category}" must be a string'
            })
            return errors
        
        if category not in self.validation_rules['valid_categories']:
            errors.append({
                'product_id': product_id,
                'field': 'category',
                'error_type': 'invalid_value',
                'message': f'Category "{category}" is not in valid categories list'
            })
        
        return errors
    
    def _validate_name(self, name: str, product_id: str) -> List[Dict[str, str]]:
        """
        Validate name field.
        
        Args:
            name: Name value to validate
            product_id: Product identifier for error reporting
            
        Returns:
            List of validation error dictionaries
        """
        errors = []
        
        if not isinstance(name, str):
            errors.append({
                'product_id': product_id,
                'field': 'name',
                'error_type': 'invalid_type',
                'message': f'Name "{name}" must be a string'
            })
            return errors
        
        name_length = len(name.strip())
        
        if name_length < self.validation_rules['min_name_length']:
            errors.append({
                'product_id': product_id,
                'field': 'name',
                'error_type': 'too_short',
                'message': f'Name "{name}" is too short (minimum {self.validation_rules["min_name_length"]} characters)'
            })
        
        if name_length > self.validation_rules['max_name_length']:
            errors.append({
                'product_id': product_id,
                'field': 'name',
                'error_type': 'too_long',
                'message': f'Name is too long (maximum {self.validation_rules["max_name_length"]} characters)'
            })
        
        return errors
    
    def _validate_source(self, source: str, product_id: str) -> List[Dict[str, str]]:
        """
        Validate source field.
        
        Args:
            source: Source value to validate
            product_id: Product identifier for error reporting
            
        Returns:
            List of validation error dictionaries
        """
        errors = []
        
        if not isinstance(source, str):
            errors.append({
                'product_id': product_id,
                'field': 'source',
                'error_type': 'invalid_type',
                'message': f'Source "{source}" must be a string'
            })
            return errors
        
        if source not in self.validation_rules['valid_sources']:
            errors.append({
                'product_id': product_id,
                'field': 'source',
                'error_type': 'invalid_value',
                'message': f'Source "{source}" is not in valid sources list: {self.validation_rules["valid_sources"]}'
            })
        
        return errors
    
    def _validate_quality_score(self, quality_score: Any, product_id: str) -> List[Dict[str, str]]:
        """
        Validate quality score field.
        
        Args:
            quality_score: Quality score value to validate
            product_id: Product identifier for error reporting
            
        Returns:
            List of validation error dictionaries
        """
        errors = []
        
        # Check if quality score is numeric
        try:
            score_float = float(quality_score)
        except (ValueError, TypeError):
            errors.append({
                'product_id': product_id,
                'field': 'quality_score',
                'error_type': 'invalid_type',
                'message': f'Quality score "{quality_score}" is not a valid number'
            })
            return errors
        
        # Check quality score range
        if score_float < self.validation_rules['min_quality_score']:
            errors.append({
                'product_id': product_id,
                'field': 'quality_score',
                'error_type': 'out_of_range',
                'message': f'Quality score {score_float} is below minimum of {self.validation_rules["min_quality_score"]}'
            })
        
        if score_float > self.validation_rules['max_quality_score']:
            errors.append({
                'product_id': product_id,
                'field': 'quality_score',
                'error_type': 'out_of_range',
                'message': f'Quality score {score_float} exceeds maximum of {self.validation_rules["max_quality_score"]}'
            })
        
        return errors
    
    def _generate_validation_report(self, original_data: List[Dict[str, Any]], 
                                  valid_data: List[Dict[str, Any]], 
                                  errors: List[Dict[str, str]]) -> Dict[str, Any]:
        """
        Generate comprehensive validation report for scraped data.
        
        Args:
            original_data: Original scraped dataset before validation
            valid_data: Dataset after validation (valid products only)
            errors: List of validation errors
            
        Returns:
            Validation report dictionary
        """
        total_products = len(original_data)
        valid_products = len(valid_data)
        invalid_products = total_products - valid_products
        
        # Calculate error statistics
        error_stats = {}
        field_errors = {}
        
        for error in errors:
            error_type = error['error_type']
            field = error['field']
            
            error_stats[error_type] = error_stats.get(error_type, 0) + 1
            field_errors[field] = field_errors.get(field, 0) + 1
        
        # Calculate data quality metrics
        quality_metrics = self._calculate_scraped_quality_metrics(valid_data) if valid_data else {}
        
        report = {
            'validation_summary': {
                'data_source': 'scraped_data',
                'total_products': total_products,
                'valid_products': valid_products,
                'invalid_products': invalid_products,
                'validation_pass_rate': round((valid_products / total_products) * 100, 2) if total_products > 0 else 0,
                'total_errors': len(errors)
            },
            'error_statistics': {
                'by_type': error_stats,
                'by_field': field_errors
            },
            'quality_metrics': quality_metrics,
            'validation_rules': self.validation_rules,
            'errors': errors[:100],  # Limit to first 100 errors for readability
            'generated_at': datetime.now().isoformat()
        }
        
        return report
    
    def _calculate_scraped_quality_metrics(self, data: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Calculate data quality metrics for valid scraped products.
        
        Args:
            data: List of valid scraped product dictionaries
            
        Returns:
            Quality metrics dictionary
        """
        if not data:
            return {}
        
        df = pd.DataFrame(data)
        
        metrics = {
            'completeness': {
                'name_completeness': (df['name'].notna() & (df['name'] != '')).mean() * 100,
                'description_completeness': (df['description'].notna() & (df['description'] != '')).mean() * 100 if 'description' in df.columns else 0,
                'category_completeness': (df['category'].notna() & (df['category'] != '')).mean() * 100,
                'image_url_completeness': (df['image_url'].notna() & (df['image_url'] != '')).mean() * 100 if 'image_url' in df.columns else 0,
                'source_url_completeness': (df['source_url'].notna() & (df['source_url'] != '')).mean() * 100 if 'source_url' in df.columns else 0
            },
            'price_statistics': {
                'min_price': float(df['price_usd'].min()),
                'max_price': float(df['price_usd'].max()),
                'avg_price': float(df['price_usd'].mean()),
                'median_price': float(df['price_usd'].median())
            },
            'category_distribution': df['category'].value_counts().to_dict(),
            'source_distribution': df['source'].value_counts().to_dict(),
            'quality_score_stats': {
                'avg_quality_score': float(df['quality_score'].mean()) if 'quality_score' in df.columns else 0,
                'min_quality_score': float(df['quality_score'].min()) if 'quality_score' in df.columns else 0,
                'max_quality_score': float(df['quality_score'].max()) if 'quality_score' in df.columns else 0
            },
            'scraped_data_specific': {
                'products_with_descriptions': len(df[df['description'].notna() & (df['description'] != '')]) if 'description' in df.columns else 0,
                'products_with_images': len(df[df['image_url'].notna() & (df['image_url'] != '')]) if 'image_url' in df.columns else 0,
                'avg_name_length': float(df['name'].str.len().mean()),
                'avg_description_length': float(df[df['description'].notna()]['description'].str.len().mean()) if 'description' in df.columns and len(df[df['description'].notna()]) > 0 else 0
            }
        }
        
        return metrics


def load_cleaned_scraped_data_csv(file_path: str) -> List[Dict[str, Any]]:
    """
    Load cleaned scraped data from CSV file.
    
    Args:
        file_path: Path to the CSV file
        
    Returns:
        List of scraped product dictionaries
    """
    try:
        df = pd.read_csv(file_path)
        data = df.to_dict('records')
        
        logger.info(f"Loaded {len(data)} scraped products from {file_path}")
        return data
        
    except FileNotFoundError:
        logger.error(f"File not found: {file_path}")
        raise
    except Exception as e:
        logger.error(f"Error loading CSV file {file_path}: {e}")
        raise


def save_scraped_validation_report(report: Dict[str, Any], output_path: str) -> None:
    """
    Save scraped data validation report to JSON file.
    
    Args:
        report: Validation report dictionary
        output_path: Path to save the JSON file
    """
    # Ensure the directory exists
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    
    try:
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(report, f, indent=2, ensure_ascii=False)
        
        logger.info(f"Scraped data validation report saved to {output_path}")
        
    except Exception as e:
        logger.error(f"Failed to save scraped validation report to {output_path}: {e}")
        raise


def save_validated_scraped_data_csv(data: List[Dict[str, Any]], output_path: str) -> None:
    """
    Save validated scraped data to CSV file.
    
    Args:
        data: List of validated scraped product dictionaries
        output_path: Path to save the CSV file
    """
    # Ensure the directory exists
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    
    try:
        # Convert to DataFrame for easy CSV export
        df = pd.DataFrame(data)
        
        # Save to CSV
        df.to_csv(output_path, index=False, encoding='utf-8')
        
        logger.info(f"Successfully saved {len(data)} validated scraped products to {output_path}")
        
    except Exception as e:
        logger.error(f"Failed to save validated scraped data to {output_path}: {e}")
        raise


def main():
    """Main function to validate cleaned scraped data."""
    # Input and output paths
    input_path = "data/cleaned_webscraper_products_latest.csv"
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    validated_output_path = f"data/validated_webscraper_products_{timestamp}.csv"
    validated_latest_path = "data/validated_webscraper_products_latest.csv"
    report_output_path = f"data/scraped_validation_report_{timestamp}.json"
    report_latest_path = "data/scraped_validation_report_latest.json"
    
    try:
        # Load cleaned scraped data
        cleaned_data = load_cleaned_scraped_data_csv(input_path)
        
        # Initialize validator
        validator = ScrapedDataValidator()
        
        # Validate scraped data
        valid_data, validation_report = validator.validate_scraped_data(cleaned_data)
        
        # Save validated data
        save_validated_scraped_data_csv(valid_data, validated_output_path)
        save_validated_scraped_data_csv(valid_data, validated_latest_path)
        
        # Save validation report
        save_scraped_validation_report(validation_report, report_output_path)
        save_scraped_validation_report(validation_report, report_latest_path)
        
        # Print summary
        summary = validation_report['validation_summary']
        logger.info("Scraped data validation completed successfully")
        logger.info(f"Validation Results:")
        logger.info(f"  Total scraped products: {summary['total_products']}")
        logger.info(f"  Valid scraped products: {summary['valid_products']}")
        logger.info(f"  Invalid scraped products: {summary['invalid_products']}")
        logger.info(f"  Pass rate: {summary['validation_pass_rate']}%")
        logger.info(f"  Total errors: {summary['total_errors']}")
        
        return valid_data, validation_report
        
    except Exception as e:
        logger.error(f"Scraped data validation failed: {e}")
        raise


if __name__ == "__main__":
    main()