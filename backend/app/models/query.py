from sqlalchemy import Column, String, DateTime, Text, Integer, Float, ForeignKey, Boolean, ARRAY
from sqlalchemy.dialects.postgresql import UUID, ARRAY
from sqlalchemy.orm import relationship
import uuid
from datetime import datetime
from backend.app.core.database import Base

class Query(Base):
    __tablename__ = "queries"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    document_id = Column(UUID(as_uuid=True), ForeignKey("documents.id"), nullable=True)
    
    # Query content
    question = Column(Text, nullable=False)
    query_type = Column(String(50), default="question")  # question, summarize, extract
    
    # Response
    answer = Column(Text, nullable=True)
    confidence_score = Column(Float, nullable=True)
    response_time_ms = Column(Integer, nullable=True)
    
    # Retrieved context
    retrieved_chunk_ids = Column(ARRAY(UUID), nullable=True)
    context_chunks = Column(ARRAY(Text), nullable=True)
    citations = Column(ARRAY(String), nullable=True)
    
    # Guardrails
    is_blocked = Column(Boolean, default=False)
    block_reason = Column(String(255), nullable=True)
    pii_detected = Column(Boolean, default=False)
    pii_types = Column(ARRAY(String), nullable=True)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    user = relationship("User", back_populates="queries")
    document = relationship("Document", back_populates="queries")
