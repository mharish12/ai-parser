from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session
import re

from app.models.shipping_address import ShippingAddress
from app.services.entity_matcher import EntityMatcherService


class AddressMatcherService(EntityMatcherService):
    """Specialized service for matching shipping addresses using AI"""
    
    def __init__(self):
        super().__init__()
    
    async def generate_searchable_text(self, address_data: Dict[str, Any]) -> str:
        """Generate normalized, searchable text for an address"""
        parts = []
        
        # Standard address components
        if address_data.get('street_address'):
            parts.append(address_data['street_address'])
        if address_data.get('street_address_2'):
            parts.append(address_data['street_address_2'])
        if address_data.get('city'):
            parts.append(address_data['city'])
        if address_data.get('state'):
            parts.append(self._normalize_state(address_data['state']))
        if address_data.get('postal_code'):
            parts.append(address_data['postal_code'])
        if address_data.get('country'):
            parts.append(address_data['country'])
        
        # Additional context
        if address_data.get('name'):
            parts.append(address_data['name'])
        if address_data.get('company'):
            parts.append(address_data['company'])
        
        searchable_text = " ".join(parts)
        
        # Normalize common variations
        searchable_text = self._normalize_address_text(searchable_text)
        
        return searchable_text
    
    def _normalize_address_text(self, text: str) -> str:
        """Normalize address text for better matching"""
        if not text:
            return ""
        
        # Convert to lowercase
        text = text.lower()
        
        # Common address abbreviations and normalizations
        replacements = {
            r'\bstreet\b': 'st',
            r'\bavenue\b': 'ave',
            r'\bboulevard\b': 'blvd',
            r'\bdrive\b': 'dr',
            r'\broad\b': 'rd',
            r'\blane\b': 'ln',
            r'\bcourt\b': 'ct',
            r'\bcircle\b': 'cir',
            r'\bparkway\b': 'pkwy',
            r'\br\.?\s*e\.?\s*\.?' : 'rte',  # Route
            r'\bn\.?\s*' : 'n ',
            r'\bs\.?\s*' : 's ',
            r'\be\.?\s*' : 'e ',
            r'\bw\.?\s*' : 'w ',
        }
        
        for pattern, replacement in replacements.items():
            text = re.sub(pattern, replacement, text, flags=re.IGNORECASE)
        
        # Remove special characters except spaces and common separators
        text = re.sub(r'[^\w\s]', ' ', text)
        
        # Normalize whitespace
        text = re.sub(r'\s+', ' ', text).strip()
        
        return text
    
    def _normalize_state(self, state: str) -> str:
        """Normalize state names and abbreviations"""
        if not state:
            return ""
        
        # Common US state abbreviations
        state_map = {
            'alabama': 'al', 'alaska': 'ak', 'arizona': 'az', 'arkansas': 'ar',
            'california': 'ca', 'colorado': 'co', 'connecticut': 'ct', 'delaware': 'de',
            'florida': 'fl', 'georgia': 'ga', 'hawaii': 'hi', 'idaho': 'id',
            'illinois': 'il', 'indiana': 'in', 'iowa': 'ia', 'kansas': 'ks',
            'kentucky': 'ky', 'louisiana': 'la', 'maine': 'me', 'maryland': 'md',
            'massachusetts': 'ma', 'michigan': 'mi', 'minnesota': 'mn', 'mississippi': 'ms',
            'missouri': 'mo', 'montana': 'mt', 'nebraska': 'ne', 'nevada': 'nv',
            'new hampshire': 'nh', 'new jersey': 'nj', 'new mexico': 'nm', 'new york': 'ny',
            'north carolina': 'nc', 'north dakota': 'nd', 'ohio': 'oh', 'oklahoma': 'ok',
            'oregon': 'or', 'pennsylvania': 'pa', 'rhode island': 'ri', 'south carolina': 'sc',
            'south dakota': 'sd', 'tennessee': 'tn', 'texas': 'tx', 'utah': 'ut',
            'vermont': 'vt', 'virginia': 'va', 'washington': 'wa', 'west virginia': 'wv',
            'wisconsin': 'wi', 'wyoming': 'wy', 'district of columbia': 'dc'
        }
        
        state_lower = state.lower().strip()
        return state_map.get(state_lower, state_lower[:2])
    
    async def create_address(
        self,
        db: Session,
        address_data: Dict[str, Any],
        auto_verify: bool = True
    ) -> ShippingAddress:
        """Create a new shipping address"""
        # Check for exact match first (fast)
        exact_match = await self.find_exact_match(
            db, 
            ShippingAddress, 
            address_data,
            ['postal_code', 'street_address', 'city']
        )
        
        if exact_match:
            return exact_match
        
        # Create new address
        return await self.create_entity(db, ShippingAddress, address_data)
    
    async def match_address(
        self,
        db: Session,
        query: str,
        city: Optional[str] = None,
        state: Optional[str] = None,
        top_k: int = 5,
        similarity_threshold: float = 0.7
    ) -> List[Dict[str, Any]]:
        """Match addresses using AI vector search"""
        # Build filters
        filters = {}
        if city:
            filters['city'] = city
        if state:
            filters['normalized_state'] = self._normalize_state(state)
        
        # Perform vector search
        matches = await self.match_entity(
            db=db,
            model=ShippingAddress,
            query=query,
            top_k=top_k,
            similarity_threshold=similarity_threshold,
            filters=filters if filters else None
        )
        
        return matches
    
    async def match_address_fuzzy(
        self,
        db: Session,
        address_data: Dict[str, Any],
        top_k: int = 5
    ) -> List[Dict[str, Any]]:
        """Match address using fuzzy matching (handles typos, variations)"""
        # Generate query from address data
        query = await self.generate_searchable_text(address_data)
        
        return await self.match_address(
            db=db,
            query=query,
            city=address_data.get('city'),
            state=address_data.get('state'),
            top_k=top_k
        )
    
    async def validate_address(
        self,
        address_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Validate address structure and completeness"""
        errors = []
        warnings = []
        
        # Required fields
        if not address_data.get('street_address'):
            errors.append("Street address is required")
        if not address_data.get('city'):
            errors.append("City is required")
        if not address_data.get('postal_code'):
            errors.append("Postal code is required")
        
        # Optional but recommended
        if not address_data.get('state'):
            warnings.append("State is recommended for accurate matching")
        if not address_data.get('country'):
            warnings.append("Country is recommended for accurate matching")
        
        # Validate postal code format (US format)
        postal_code = address_data.get('postal_code', '')
        if postal_code and not re.match(r'^\d{5}(-\d{4})?$', postal_code):
            warnings.append("Postal code format might be incorrect")
        
        return {
            "is_valid": len(errors) == 0,
            "errors": errors,
            "warnings": warnings
        }
    
    async def enrich_address(
        self,
        db: Session,
        address: ShippingAddress
    ) -> ShippingAddress:
        """Enrich address with additional data (geocoding, verification, etc.)"""
        # Add normalized versions for better matching
        if address.street_address:
            address.normalized_street = self._normalize_address_text(address.street_address)
        if address.city:
            address.normalized_city = self._normalize_address_text(address.city)
        if address.state:
            address.normalized_state = self._normalize_state(address.state)
        if address.postal_code:
            address.normalized_postal_code = address.postal_code.replace('-', '').strip()
        
        db.commit()
        db.refresh(address)
        
        return address
