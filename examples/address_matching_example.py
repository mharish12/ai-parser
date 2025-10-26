"""
Example: Address Matching System Usage

This script demonstrates how to use the address matching system
to create and search for shipping addresses using AI-powered vector search.
"""

import asyncio
import sys
import os

# Add the backend directory to the path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'backend'))

from sqlalchemy.orm import Session
from app.core.database import SessionLocal
from app.services.address_matcher import AddressMatcherService


async def main():
    """Demonstrate address matching capabilities"""
    
    # Initialize the address matcher service
    address_matcher = AddressMatcherService()
    
    # Get database session
    db = SessionLocal()
    
    try:
        print("🏢 Address Matching System Demo")
        print("=" * 50)
        
        # Example 1: Create addresses
        print("\n1️⃣  Creating addresses...")
        
        addresses_to_create = [
            {
                "street_address": "123 Main Street",
                "city": "New York",
                "state": "NY",
                "postal_code": "10001",
                "country": "US",
                "name": "John Doe",
                "company": "ACME Corp"
            },
            {
                "street_address": "456 Oak Avenue",
                "street_address_2": "Suite 200",
                "city": "Los Angeles",
                "state": "CA",
                "postal_code": "90001",
                "country": "US",
                "name": "Jane Smith",
                "email": "jane@example.com"
            },
            {
                "street_address": "789 Pine Blvd",
                "city": "Chicago",
                "state": "IL",
                "postal_code": "60601",
                "country": "US",
                "name": "Bob Johnson",
                "phone": "(312) 555-1234"
            }
        ]
        
        created_addresses = []
        for addr_data in addresses_to_create:
            address = await address_matcher.create_address(db, addr_data)
            created_addresses.append(address)
            print(f"   ✓ Created: {address.street_address}, {address.city}, {address.state}")
        
        # Example 2: Search for exact matches
        print("\n2️⃣  Searching for addresses...")
        
        # Search for "123 Main St" (with abbreviation)
        matches = await address_matcher.match_address(
            db=db,
            query="123 Main St",
            top_k=3
        )
        
        print(f"   Found {len(matches)} matches for '123 Main St'")
        for match in matches:
            print(f"   - {match['street_address']}, {match['city']} (similarity: {match['similarity']:.3f})")
        
        # Example 3: Fuzzy matching (handles typos)
        print("\n3️⃣  Fuzzy matching (handles typos and variations)...")
        
        # Try to match with misspellings and variations
        fuzzy_query = {
            "street_address": "123 Main Str",  # Typo
            "city": "New York",
            "state": "NY",
            "postal_code": "10001"
        }
        
        fuzzy_matches = await address_matcher.match_address_fuzzy(
            db=db,
            address_data=fuzzy_query,
            top_k=3
        )
        
        print(f"   Found {len(fuzzy_matches)} matches for fuzzy query")
        for match in fuzzy_matches:
            print(f"   - {match['street_address']}, {match['city']} (similarity: {match['similarity']:.3f})")
        
        # Example 4: Search with filters
        print("\n4️⃣  Searching with location filters...")
        
        california_matches = await address_matcher.match_address(
            db=db,
            query="Avenue",
            state="CA",
            top_k=5
        )
        
        print(f"   Found {len(california_matches)} addresses in California")
        for match in california_matches:
            print(f"   - {match['street_address']}, {match['city']}")
        
        # Example 5: Validate address structure
        print("\n5️⃣  Validating addresses...")
        
        test_address = {
            "street_address": "321 Elm Street",
            "city": "Boston",
            "postal_code": "02101"
        }
        
        validation = await address_matcher.validate_address(test_address)
        print(f"   Validation result: {'✓ Valid' if validation['is_valid'] else '✗ Invalid'}")
        if validation['warnings']:
            print(f"   Warnings: {', '.join(validation['warnings'])}")
        
        print("\n" + "=" * 50)
        print("✅ Demo completed successfully!")
        
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
    
    finally:
        db.close()


if __name__ == "__main__":
    asyncio.run(main())
