from sqlalchemy import Column, String, Text, DateTime, Integer, Float, ForeignKey, JSON
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
import uuid
from datetime import datetime
from backend.app.core.database import Base

class Product(Base):
    __tablename__ = "products"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(500), nullable=False)
    sku = Column(String(100), unique=True, nullable=True)
    description = Column(Text, nullable=True)
    price = Column(Float, nullable=True)
    category = Column(String(200), nullable=True)
    brand = Column(String(200), nullable=True)
    quantity = Column(Integer, nullable=True)
    unit = Column(String(50), nullable=True)
    
    # Metadata
    confidence_score = Column(Float, default=0.0)
    extraction_method = Column(String(50), default="ocr")  # ocr, nlp, manual
    source_document_id = Column(UUID(as_uuid=True), ForeignKey("documents.id"), nullable=True)
    raw_text = Column(Text, nullable=True)
    bounding_box = Column(JSON, nullable=True)  # For image coordinates
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    document = relationship("Document", back_populates="products")
    training_data = relationship("ProductTrainingData", back_populates="product")

class ProductTrainingData(Base):
    __tablename__ = "product_training_data"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    product_id = Column(UUID(as_uuid=True), ForeignKey("products.id"), nullable=False)
    
    # Training input
    raw_text = Column(Text, nullable=False)
    image_path = Column(String(500), nullable=True)
    
    # Corrected labels
    corrected_name = Column(String(500), nullable=True)
    corrected_sku = Column(String(100), nullable=True)
    corrected_description = Column(Text, nullable=True)
    corrected_price = Column(Float, nullable=True)
    corrected_category = Column(String(200), nullable=True)
    corrected_brand = Column(String(200), nullable=True)
    corrected_quantity = Column(Integer, nullable=True)
    corrected_unit = Column(String(50), nullable=True)
    
    # Training metadata
    is_verified = Column(Integer, default=0)  # 0: pending, 1: verified, -1: rejected
    verified_by = Column(String(100), nullable=True)
    verification_notes = Column(Text, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    product = relationship("Product", back_populates="training_data")

class ExtractionSession(Base):
    __tablename__ = "extraction_sessions"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    session_name = Column(String(200), nullable=False)
    
    # Input data
    uploaded_files = Column(JSON, nullable=True)  # List of file paths
    chat_messages = Column(JSON, nullable=True)  # List of chat messages
    
    # Results
    extracted_products = Column(JSON, nullable=True)  # List of product IDs
    extraction_status = Column(String(50), default="pending")  # pending, processing, completed, failed
    error_message = Column(Text, nullable=True)
    
    # Statistics
    total_files = Column(Integer, default=0)
    processed_files = Column(Integer, default=0)
    total_products_found = Column(Integer, default=0)
    confidence_avg = Column(Float, default=0.0)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    completed_at = Column(DateTime, nullable=True)
    
    # Relationships
    user = relationship("User", back_populates="extraction_sessions")
