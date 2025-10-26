from sqlalchemy import Column, String, Integer, Float
from sqlalchemy.dialects.postgresql import UUID
from app.models.base_entity import BaseSearchableModel


class ShippingAddress(BaseSearchableModel):
    """Shipping address entity with vector search capabilities"""
    __tablename__ = "shipping_addresses"
    
    # Address fields
    street_address = Column(String(500), nullable=True)
    street_address_2 = Column(String(500), nullable=True)
    city = Column(String(100), nullable=True)
    state = Column(String(100), nullable=True)
    postal_code = Column(String(20), nullable=True)
    country = Column(String(100), nullable=True)
    
    # Additional info
    name = Column(String(255), nullable=True)  # Recipient name
    company = Column(String(255), nullable=True)
    phone = Column(String(50), nullable=True)
    email = Column(String(255), nullable=True)
    
    # Address components for better matching
    normalized_street = Column(String(500), nullable=True)
    normalized_city = Column(String(100), nullable=True)
    normalized_state = Column(String(100), nullable=True)
    normalized_postal_code = Column(String(20), nullable=True)
    
    # Geographic data (optional)
    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)
    
    # Address verification
    is_verified = Column(String(10), default="unknown")  # verified, unverified, unknown
    verification_source = Column(String(100), nullable=True)
    
    # Quality score
    confidence_score = Column(Float, default=1.0)
    
    # Foreign key to documents if this address came from a document
    source_document_id = Column(UUID(as_uuid=True), nullable=True)
    
    def to_dict(self):
        """Convert to dictionary for API responses"""
        return {
            "id": str(self.id),
            "street_address": self.street_address,
            "street_address_2": self.street_address_2,
            "city": self.city,
            "state": self.state,
            "postal_code": self.postal_code,
            "country": self.country,
            "name": self.name,
            "company": self.company,
            "phone": self.phone,
            "email": self.email,
            "searchable_text": self.searchable_text,
            "confidence_score": self.confidence_score,
            "is_verified": self.is_verified,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "metadata": self.metadata
        }
    
    def __repr__(self):
        return f"<ShippingAddress {self.city}, {self.state}, {self.postal_code}>"
