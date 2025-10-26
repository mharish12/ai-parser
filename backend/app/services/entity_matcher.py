from sqlalchemy.orm import Session
from sqlalchemy import text, func
from typing import List, Dict, Any, Optional, Type, Tuple
import json
from datetime import datetime

from app.models.base_entity import BaseSearchableModel
from app.services.embeddings import EmbeddingService
from app.core.config import settings


class EntityMatcherService:
    """Base service for matching entities using vector search and AI"""
    
    def __init__(self):
        self.embedding_service = EmbeddingService()
    
    async def generate_searchable_text(self, entity_data: Dict[str, Any]) -> str:
        """
        Generate a normalized, searchable text representation of an entity.
        Override this in subclasses for specific entity types.
        """
        # Default implementation: convert all non-null fields to a string
        parts = []
        for key, value in entity_data.items():
            if value and key not in ['id', 'created_at', 'updated_at', 'metadata']:
                parts.append(str(value))
        return " ".join(parts)
    
    async def create_entity(
        self, 
        db: Session, 
        model: Type[BaseSearchableModel],
        entity_data: Dict[str, Any],
        additional_metadata: Optional[Dict] = None
    ) -> BaseSearchableModel:
        """Create a new entity with automatic embedding generation"""
        try:
            # Generate searchable text
            searchable_text = await self.generate_searchable_text(entity_data)
            
            # Generate embedding
            embedding = await self.embedding_service.generate_embedding(searchable_text)
            
            # Prepare metadata
            metadata_json = None
            if additional_metadata:
                metadata_json = json.dumps(additional_metadata)
            
            # Create entity instance
            entity = model(
                **entity_data,
                searchable_text=searchable_text,
                embedding=embedding,
                metadata=metadata_json
            )
            
            db.add(entity)
            db.commit()
            db.refresh(entity)
            
            return entity
            
        except Exception as e:
            db.rollback()
            raise Exception(f"Failed to create entity: {str(e)}")
    
    async def match_entity(
        self,
        db: Session,
        model: Type[BaseSearchableModel],
        query: str,
        top_k: int = 5,
        similarity_threshold: float = None,
        filters: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        """
        Match entities using vector similarity search
        
        Args:
            db: Database session
            model: The entity model to search
            query: Query string to match against
            top_k: Number of results to return
            similarity_threshold: Minimum similarity score
            filters: Additional filters to apply (e.g., {'city': 'New York'})
        
        Returns:
            List of matched entities with similarity scores
        """
        try:
            # Generate query embedding
            query_embedding = await self.embedding_service.generate_embedding(query)
            
            # Set threshold
            if similarity_threshold is None:
                similarity_threshold = settings.similarity_threshold
            
            # Start building query
            sql_query = f"""
                SELECT 
                    *,
                    1 - (embedding <=> :query_embedding) as similarity
                FROM {model.__tablename__}
                WHERE embedding IS NOT NULL
            """
            
            params = {"query_embedding": query_embedding}
            
            # Add filters if provided
            if filters:
                for key, value in filters.items():
                    sql_query += f" AND {key} = :{key}"
                    params[key] = value
            
            # Add similarity threshold
            sql_query += """
                AND (1 - (embedding <=> :query_embedding)) >= :threshold
                ORDER BY embedding <=> :query_embedding
                LIMIT :top_k
            """
            
            params["threshold"] = similarity_threshold
            params["top_k"] = top_k
            
            # Execute query
            result = db.execute(text(sql_query), params)
            
            # Process results
            matches = []
            for row in result:
                match_dict = dict(row._mapping)
                similarity = float(match_dict.pop('similarity'))
                
                matches.append({
                    **match_dict,
                    "similarity": similarity
                })
            
            # Update search statistics for matched entities
            await self._update_search_statistics(db, model, [m['id'] for m in matches])
            
            return matches
            
        except Exception as e:
            raise Exception(f"Entity matching failed: {str(e)}")
    
    async def _update_search_statistics(
        self, 
        db: Session, 
        model: Type[BaseSearchableModel],
        entity_ids: List
    ):
        """Update search statistics for matched entities"""
        try:
            if not entity_ids:
                return
            
            # Update search count and last searched timestamp
            db.execute(
                text(f"""
                    UPDATE {model.__tablename__}
                    SET search_count = search_count + 1,
                        last_searched_at = :timestamp
                    WHERE id = ANY(:ids)
                """),
                {"ids": entity_ids, "timestamp": datetime.utcnow()}
            )
            db.commit()
            
        except Exception as e:
            print(f"Failed to update search statistics: {e}")
    
    async def find_exact_match(
        self,
        db: Session,
        model: Type[BaseSearchableModel],
        entity_data: Dict[str, Any],
        exact_fields: List[str]
    ) -> Optional[BaseSearchableModel]:
        """
        Find an exact match using specific fields (faster than vector search)
        
        Args:
            db: Database session
            model: The entity model to search
            entity_data: Entity data to match
            exact_fields: List of fields to match exactly
        """
        try:
            query = db.query(model)
            
            for field in exact_fields:
                if field in entity_data and entity_data[field]:
                    query = query.filter(getattr(model, field) == entity_data[field])
            
            return query.first()
            
        except Exception as e:
            raise Exception(f"Exact match failed: {str(e)}")
    
    async def batch_create_entities(
        self,
        db: Session,
        model: Type[BaseSearchableModel],
        entities_data: List[Dict[str, Any]],
        batch_size: int = 10
    ) -> List[BaseSearchableModel]:
        """Create multiple entities efficiently"""
        created_entities = []
        
        for i in range(0, len(entities_data), batch_size):
            batch = entities_data[i:i + batch_size]
            
            for entity_data in batch:
                entity = await self.create_entity(db, model, entity_data)
                created_entities.append(entity)
            
            db.commit()
        
        return created_entities
    
    async def update_entity_embedding(
        self,
        db: Session,
        entity: BaseSearchableModel
    ):
        """Update the embedding for an existing entity"""
        try:
            # Regenerate searchable text and embedding
            entity_dict = {c.name: getattr(entity, c.name) for c in entity.__table__.columns}
            searchable_text = await self.generate_searchable_text(entity_dict)
            embedding = await self.embedding_service.generate_embedding(searchable_text)
            
            # Update entity
            entity.searchable_text = searchable_text
            entity.embedding = embedding
            entity.updated_at = datetime.utcnow()
            
            db.commit()
            db.refresh(entity)
            
            return entity
            
        except Exception as e:
            db.rollback()
            raise Exception(f"Failed to update entity embedding: {str(e)}")
