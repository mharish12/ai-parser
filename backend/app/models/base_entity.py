from sqlalchemy import Column, String, DateTime, Text, Integer, Float, ARRAY, Index
from sqlalchemy.dialects.postgresql import UUID
from datetime import datetime
import uuid
from app.core.database import Base


class VectorEmbeddedEntityMixin:
    """Mixin for entities that support vector search and embeddings"""
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Searchable text - the text representation used for embeddings
    searchable_text = Column(Text, nullable=False)
    
    # Vector embedding for semantic search
    embedding = Column(ARRAY(Float), nullable=True)  # Vector embedding using array
    
    # Metadata for the entity
    metadata = Column(Text, nullable=True)  # JSON string for additional metadata
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    last_searched_at = Column(DateTime, nullable=True)  # Track when this entity was matched
    
    # Search statistics
    search_count = Column(Integer, default=0)  # How many times this was matched
    average_similarity = Column(Float, nullable=True)  # Average similarity score
    
    @classmethod
    def get_embedding_dimension(cls):
        """Get the dimension of the embedding vector"""
        return 1536
    
    @classmethod
    def get_table_name(cls):
        """Get the table name for this entity"""
        return cls.__tablename__


class BaseSearchableModel(Base, VectorEmbeddedEntityMixin):
    """Abstract base model for searchable entities"""
    __abstract__ = True
