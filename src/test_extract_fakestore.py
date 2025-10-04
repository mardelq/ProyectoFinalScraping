"""
Simple test script for FakeStore API extraction functionality.
"""

import json
import os
from extract_fakestore import FakeStoreAPIClient, save_raw_data


def test_api_client():
    """Test the FakeStore API client functionality."""
    print("Testing FakeStore API client...")
    
    client = FakeStoreAPIClient()
    
    # Test fetching all products
    products = client.fetch_all_products()
    
    # Verify we got products
    assert len(products) > 0, "Should fetch at least one product"
    print(f"✓ Fetched {len(products)} products")
    
    # Verify product structure
    first_product = products[0]
    required_fields = ['id', 'title', 'price', 'category', 'source', 'extracted_at']
    
    for field in required_fields:
        assert field in first_product, f"Product should have {field} field"
    
    print("✓ Product structure is correct")
    
    # Verify source metadata
    assert first_product['source'] == 'fakestore_api', "Source should be 'fakestore_api'"
    print("✓ Source metadata is correct")
    
    return products


def test_save_functionality():
    """Test the save raw data functionality."""
    print("\nTesting save functionality...")
    
    # Create test data
    test_data = [
        {
            "id": 999,
            "title": "Test Product",
            "price": 99.99,
            "category": "test",
            "source": "fakestore_api",
            "extracted_at": "2025-01-01T00:00:00"
        }
    ]
    
    test_file = "data/test_products.json"
    
    # Save test data
    save_raw_data(test_data, test_file)
    
    # Verify file was created
    assert os.path.exists(test_file), "Test file should be created"
    print("✓ File creation successful")
    
    # Verify file contents
    with open(test_file, 'r') as f:
        loaded_data = json.load(f)
    
    assert loaded_data == test_data, "Loaded data should match saved data"
    print("✓ File contents are correct")
    
    # Clean up
    os.remove(test_file)
    print("✓ Test cleanup completed")


def test_requirements_compliance():
    """Test compliance with requirements 1.1, 1.2, 1.3."""
    print("\nTesting requirements compliance...")
    
    # Requirement 1.1: Extract product data from FakeStore API
    client = FakeStoreAPIClient()
    products = client.fetch_all_products()
    assert len(products) > 0, "Should extract product data from FakeStore API"
    print("✓ Requirement 1.1: FakeStore API extraction working")
    
    # Requirement 1.2: Fetch data from FakeStore API (verified above)
    print("✓ Requirement 1.2: Data fetching from FakeStore API working")
    
    # Requirement 1.3: Combine data sources (for now just FakeStore, web scraping in future task)
    # Verify that we have the structure to combine data sources
    for product in products[:3]:  # Check first 3 products
        assert 'source' in product, "Products should have source field for data combination"
        assert product['source'] == 'fakestore_api', "Source should be properly identified"
    
    print("✓ Requirement 1.3: Data source identification ready for combination")


if __name__ == "__main__":
    print("Running FakeStore API extraction tests...\n")
    
    try:
        # Run tests
        products = test_api_client()
        test_save_functionality()
        test_requirements_compliance()
        
        print(f"\n🎉 All tests passed! Successfully extracted {len(products)} products from FakeStore API.")
        
    except Exception as e:
        print(f"\n❌ Test failed: {e}")
        raise