from sqlalchemy.orm import Session
from sqlalchemy import text
from typing import List, Dict, Any, Optional, Tuple
import numpy as np
from backend.app.models.chunk import Chunk
from backend.app.services.embeddings import EmbeddingService
from backend.app.core.config import settings

class VectorSearchService:
    """Handles vector similarity search using pgvector"""
    
    def __init__(self):
        self.embedding_service = EmbeddingService()
    
    async def search_similar_chunks(self, db: Session, query: str, 
                                  document_id: Optional[str] = None, 
                                  top_k: int = 5, 
                                  threshold: float = None) -> List[Dict[str, Any]]:
        """Search for similar chunks using vector similarity"""
        try:
            # Generate query embedding
            query_embedding = await self.embedding_service.generate_embedding(query)
            
            # Build SQL query for vector similarity search
            if document_id:
                sql_query = text("""
                    SELECT c.id, c.text, c.chunk_index, c.page_number, c.section_title,
                           c.document_id, c.created_at,
                           1 - (c.embedding <=> :query_embedding) as similarity
                    FROM chunks c
                    WHERE c.document_id = :document_id
                    ORDER BY c.embedding <=> :query_embedding
                    LIMIT :top_k
                """)
                result = db.execute(sql_query, {
                    "query_embedding": query_embedding,
                    "document_id": document_id,
                    "top_k": top_k
                })
            else:
                sql_query = text("""
                    SELECT c.id, c.text, c.chunk_index, c.page_number, c.section_title,
                           c.document_id, c.created_at,
                           1 - (c.embedding <=> :query_embedding) as similarity
                    FROM chunks c
                    ORDER BY c.embedding <=> :query_embedding
                    LIMIT :top_k
                """)
                result = db.execute(sql_query, {
                    "query_embedding": query_embedding,
                    "top_k": top_k
                })
            
            chunks = []
            for row in result:
                similarity = float(row.similarity)
                
                # Apply threshold filter
                if threshold is None:
                    threshold = settings.similarity_threshold
                
                if similarity >= threshold:
                    chunks.append({
                        "id": str(row.id),
                        "text": row.text,
                        "chunk_index": row.chunk_index,
                        "page_number": row.page_number,
                        "section_title": row.section_title,
                        "document_id": str(row.document_id),
                        "similarity": similarity,
                        "created_at": row.created_at.isoformat()
                    })
            
            return chunks
            
        except Exception as e:
            raise Exception(f"Vector search failed: {str(e)}")

    async def store_chunk_embeddings(self, db: Session, chunks: List[Dict[str, Any]]) -> bool:
        """Store chunk embeddings in the database"""
        try:
            for chunk in chunks:
                if "embedding" in chunk and chunk["embedding"]:
                    # Update chunk with embedding
                    db_chunk = db.query(Chunk).filter(Chunk.id == chunk["id"]).first()
                    if db_chunk:
                        db_chunk.embedding = chunk["embedding"]

            db.commit()
            return True

        except Exception as e:
            db.rollback()
            raise Exception(f"Failed to store embeddings: {str(e)}")

    async def process_document_chunks(self, db: Session, document_id: str) -> bool:
        """Process all chunks for a document and generate embeddings"""
        try:
            # Get all chunks for the document
            chunks = db.query(Chunk).filter(Chunk.document_id == document_id).all()
            
            if not chunks:
                return False
            
            # Generate embeddings for all chunks
            texts = [chunk.text for chunk in chunks]
            embeddings = await self.embedding_service.generate_embeddings_batch(texts)
            
            # Update chunks with embeddings
            for chunk, embedding in zip(chunks, embeddings):
                chunk.embedding = embedding
            
            db.commit()
            return True
            
        except Exception as e:
            db.rollback()
            raise Exception(f"Failed to process document chunks: {str(e)}")
    
    async def get_document_summary_embedding(self, db: Session, document_id: str) -> Optional[List[float]]:
        """Get or generate summary embedding for a document"""
        try:
            # Get document summary
            from app.models.document import Document
            document = db.query(Document).filter(Document.id == document_id).first()
            
            if not document or not document.summary:
                return None
            
            # Generate embedding for summary
            summary_embedding = await self.embedding_service.generate_embedding(document.summary)
            return summary_embedding
            
        except Exception as e:
            print(f"Failed to get document summary embedding: {e}")
            return None
    
    async def search_by_semantic_similarity(self, db: Session, query: str, 
                                          document_ids: List[str] = None,
                                          top_k: int = 10) -> List[Dict[str, Any]]:
        """Advanced semantic search across multiple documents"""
        try:
            # Generate query embedding
            query_embedding = await self.embedding_service.generate_embedding(query)
            
            # Build dynamic query
            base_sql = """
                SELECT c.id, c.text, c.chunk_index, c.page_number, c.section_title,
                       c.document_id, c.created_at, d.title as document_title,
                       1 - (c.embedding <=> :query_embedding) as similarity
                FROM chunks c
                JOIN documents d ON c.document_id = d.id
                WHERE c.embedding IS NOT NULL
            """
            
            params = {"query_embedding": query_embedding}
            
            if document_ids:
                base_sql += " AND c.document_id = ANY(:document_ids)"
                params["document_ids"] = document_ids
            
            base_sql += """
                ORDER BY c.embedding <=> :query_embedding
                LIMIT :top_k
            """
            params["top_k"] = top_k
            
            result = db.execute(text(base_sql), params)
            
            chunks = []
            for row in result:
                similarity = float(row.similarity)
                if similarity >= settings.similarity_threshold:
                    chunks.append({
                        "id": str(row.id),
                        "text": row.text,
                        "chunk_index": row.chunk_index,
                        "page_number": row.page_number,
                        "section_title": row.section_title,
                        "document_id": str(row.document_id),
                        "document_title": row.document_title,
                        "similarity": similarity,
                        "created_at": row.created_at.isoformat()
                    })
            
            return chunks
            
        except Exception as e:
            raise Exception(f"Semantic search failed: {str(e)}")
