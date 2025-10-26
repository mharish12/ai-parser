"""
Database migration to add product-related tables
Run this script to add the new product tables to your database
"""

import asyncio
import sys
import os

# Add the backend directory to the Python path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backend.app.core.database import engine, Base
from backend.app.models.product import Product, ProductTrainingData, ExtractionSession

async def create_product_tables():
    """Create the product-related tables"""
    try:
        # Create all tables
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        
        print("✅ Product tables created successfully!")
        print("Created tables:")
        print("  - products")
        print("  - product_training_data")
        print("  - extraction_sessions")
        
    except Exception as e:
        print(f"❌ Error creating tables: {e}")
        raise

if __name__ == "__main__":
    asyncio.run(create_product_tables())
