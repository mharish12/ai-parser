from sqlalchemy import Column, String, DateTime, Text, Integer, Float, ForeignKey, ARRAY
from sqlalchemy.dialects.postgresql import UUID, ARRAY
from sqlalchemy.orm import relationship
import uuid
from datetime import datetime
from backend.app.core.database import Base

class Chunk(Base):
    __tablename__ = "chunks"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    document_id = Column(UUID(as_uuid=True), ForeignKey("documents.id"), nullable=False)
    
    # Chunk content
    text = Column(Text, nullable=False)
    chunk_index = Column(Integer, nullable=False)
    page_number = Column(Integer, nullable=True)
    section_title = Column(String(255), nullable=True)
    
    # Embedding and metadata
    embedding = Column(ARRAY(Float), nullable=True)  # Vector embedding
    token_count = Column(Integer, nullable=True)
    character_count = Column(Integer, nullable=True)
    
    # Search metadata
    keywords = Column(ARRAY(String), nullable=True)
    entities = Column(ARRAY(String), nullable=True)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    document = relationship("Document", back_populates="chunks")
