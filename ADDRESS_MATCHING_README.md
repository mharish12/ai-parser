# Address Matching System with AI-Powered Vector Search

This document describes the base entity matching system and the shipping address matching implementation.

## Overview

The system provides a **flexible, extensible foundation** for matching any type of entity using AI-powered vector embeddings. The base system can be extended to match addresses, products, customers, or any other entity type.

## Architecture

### Base System Components

1. **Base Entity Model** (`backend/app/models/base_entity.py`)

   - `VectorEmbeddedEntityMixin`: Provides embedding support for any entity
   - `BaseSearchableModel`: Abstract base for searchable entities
   - Automatic embedding generation and search capabilities

2. **Entity Matcher Service** (`backend/app/services/entity_matcher.py`)
   - Generic matching service for any entity type
   - Vector similarity search using pgvector
   - Batch operations and statistics tracking
   - Exact and fuzzy matching

### Address Matching Implementation

The shipping address system extends the base framework with address-specific features:

1. **Shipping Address Model** (`backend/app/models/shipping_address.py`)

   - Comprehensive address fields
   - Normalization support
   - Search statistics
   - Verification tracking

2. **Address Matcher Service** (`backend/app/services/address_matcher.py`)
   - Address-specific normalization
   - State abbreviation handling
   - Street name normalization (St., Ave., etc.)
   - Fuzzy matching for typos and variations
   - Address validation

## API Endpoints

### Address Management

#### Create Address

```http
POST /api/addresses/create
Content-Type: application/json

{
  "street_address": "123 Main St",
  "city": "New York",
  "state": "NY",
  "postal_code": "10001",
  "country": "US",
  "name": "John Doe",
  "company": "ACME Corp"
}
```

#### Match Address (AI Vector Search)

```http
POST /api/addresses/match
Content-Type: application/json

{
  "query": "123 Main Street New York",
  "city": "New York",
  "state": "NY",
  "top_k": 5,
  "similarity_threshold": 0.7
}
```

#### Fuzzy Match (Handles Typos)

```http
POST /api/addresses/match-fuzzy
Content-Type: application/json

{
  "street_address": "123 Main St",
  "city": "New York",
  "state": "NY",
  "postal_code": "10001",
  "top_k": 5
}
```

#### List Addresses

```http
GET /api/addresses/?skip=0&limit=10
```

#### Get Address by ID

```http
GET /api/addresses/{address_id}
```

#### Update Address

```http
PUT /api/addresses/{address_id}
Content-Type: application/json

{
  "street_address": "456 Oak Ave",
  ...
}
```

#### Validate Address

```http
POST /api/addresses/validate
Content-Type: application/json

{
  "street_address": "123 Main St",
  "city": "New York",
  "postal_code": "10001"
}
```

#### Batch Create

```http
POST /api/addresses/batch-create
Content-Type: application/json

[
  {
    "street_address": "123 Main St",
    "city": "New York",
    "state": "NY",
    "postal_code": "10001"
  },
  {
    "street_address": "456 Oak Ave",
    "city": "Los Angeles",
    "state": "CA",
    "postal_code": "90001"
  }
]
```

## How to Extend for Other Entity Types

### Step 1: Create Your Entity Model

Create a new model that extends `BaseSearchableModel`:

```python
from backend.app.models.base_entity import BaseSearchableModel
from sqlalchemy import Column, String

class Customer(BaseSearchableModel):
    """Customer entity with vector search"""
    __tablename__ = "customers"

    name = Column(String(255), nullable=False)
    email = Column(String(255), nullable=True)
    phone = Column(String(50), nullable=True)
    company = Column(String(255), nullable=True)

    def to_dict(self):
        return {
            "id": str(self.id),
            "name": self.name,
            "email": self.email,
            ...
        }
```

### Step 2: Create a Specialized Matcher Service

Extend `EntityMatcherService` with your custom logic:

```python
from backend.app.services.entity_matcher import EntityMatcherService
from typing import Dict, Any

class CustomerMatcherService(EntityMatcherService):
    """Customer matching service"""

    async def generate_searchable_text(self, customer_data: Dict[str, Any]) -> str:
        """Generate searchable text for customer"""
        parts = []
        if customer_data.get('name'):
            parts.append(customer_data['name'])
        if customer_data.get('email'):
            parts.append(customer_data['email'])
        if customer_data.get('company'):
            parts.append(customer_data['company'])

        return " ".join(parts)

    async def match_customer_by_email(
        self, db, email: str, top_k: int = 1
    ) -> List[Dict]:
        """Specialized matching by email"""
        return await self.match_entity(
            db=db,
            model=Customer,
            query=email,
            top_k=top_k,
            filters={'email': email}
        )
```

### Step 3: Create API Routes

Create routes in `backend/app/api/routes/`:

```python
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from backend.app.core.database import get_db
from backend.app.services.customer_matcher import CustomerMatcherService

router = APIRouter()
customer_matcher = CustomerMatcherService()

@router.post("/match")
async def match_customer(
    query: str,
    db: Session = Depends(get_db)
):
    matches = await customer_matcher.match_entity(
        db=db,
        model=Customer,
        query=query,
        top_k=5
    )
    return {"matches": matches}
```

### Step 4: Register Routes

Add to `backend/main.py`:

```python
from app.api.routes import customers
app.include_router(customers.router, prefix="/api/customers", tags=["customers"])
```

## Features

### AI-Powered Matching

- Uses OpenAI embeddings for semantic understanding
- Handles typos, abbreviations, and variations
- Configurable similarity threshold

### Address Normalization

- Street abbreviations (St, Ave, Blvd, etc.)
- State name to abbreviation conversion
- Case-insensitive matching
- Special character handling

### Search Statistics

- Tracks search frequency
- Records last search time
- Calculates average similarity scores

### Performance Features

- Exact match checking (fast path)
- Batch operations
- Indexed searches
- Efficient vector similarity queries

## Configuration

### Similarity Threshold

Control matching precision in `.env`:

```bash
SIMILARITY_THRESHOLD=0.7  # 0.0 to 1.0
```

### Embedding Model

Default uses OpenAI, falls back to SentenceTransformer:

```python
# Uses OpenAI if API key is set
OPENAI_API_KEY=your_key_here
```

## Example Use Cases

### 1. Matching Addresses from Documents

```python
# Extract address from document
address_data = extract_address_from_document(doc)

# Create or match address
address = await address_matcher.create_address(db, address_data)

# If similar address exists, it will be matched automatically
```

### 2. Searching for Existing Addresses

```python
# Find similar addresses
matches = await address_matcher.match_address_fuzzy(
    db=db,
    address_data={"street_address": "123 Main St", "city": "NYC"},
    top_k=5
)
```

### 3. Deduplicating Address Lists

```python
addresses = load_addresses()
seen = set()

for addr in addresses:
    # Check if we've seen similar address
    matches = await address_matcher.match_address_fuzzy(db, addr)

    if matches and matches[0]['similarity'] > 0.95:
        # Likely duplicate
        continue

    # Create new address
    await address_matcher.create_address(db, addr)
    seen.add(addr['id'])
```

## Testing

Test the API using curl or Postman:

```bash
# Create an address
curl -X POST http://localhost:8000/api/addresses/create \
  -H "Content-Type: application/json" \
  -d '{
    "street_address": "123 Main St",
    "city": "New York",
    "state": "NY",
    "postal_code": "10001",
    "country": "US"
  }'

# Match addresses
curl -X POST http://localhost:8000/api/addresses/match \
  -H "Content-Type: application/json" \
  -d '{
    "query": "123 main street",
    "top_k": 5
  }'
```

## Database Schema

The `shipping_addresses` table includes:

- Standard address fields
- Normalized fields for better matching
- Vector embeddings (ARRAY type)
- Search statistics
- Metadata (JSON)

## Performance Considerations

1. **Embedding Generation**: First-time creation requires API call
2. **Vector Search**: Optimized with pgvector indexes
3. **Exact Matches**: Fast path for perfect matches
4. **Batch Operations**: Efficient for bulk imports

## Future Enhancements

- [ ] Geocoding integration
- [ ] USPS address verification API
- [ ] International address support
- [ ] Fuzzy matching for phone numbers
- [ ] Address deduplication jobs
- [ ] Real-time address suggestions

## Troubleshooting

### No matches returned

- Lower the `similarity_threshold`
- Check if embeddings are generated (`embedding IS NOT NULL`)
- Verify the query text is meaningful

### Slow searches

- Add database indexes for common filters
- Reduce `top_k` parameter
- Use exact match checks first

### Embedding generation fails

- Check OpenAI API key
- Verify network connectivity
- Check API rate limits
