import openai
import numpy as np
from typing import List, Dict, Any, Optional, Tuple
import tiktoken
from app.core.config import settings

class EmbeddingService:
    """Handles text embeddings generation and vector operations"""
    
    def __init__(self):
        self.openai_client = openai.OpenAI(api_key=settings.openai_api_key)
        self._sentence_transformer = None
        self.encoding = tiktoken.get_encoding("cl100k_base")
    
    @property
    def sentence_transformer(self):
        """Lazy load sentence transformer"""
        if self._sentence_transformer is None:
            try:
                from sentence_transformers import SentenceTransformer
                self._sentence_transformer = SentenceTransformer('all-MiniLM-L6-v2')
            except Exception as e:
                print(f"Failed to load SentenceTransformer: {e}")
                self._sentence_transformer = False
        return self._sentence_transformer if self._sentence_transformer else None
    
    async def generate_embedding(self, text: str, model: str = "openai") -> List[float]:
        """Generate embedding for given text"""
        try:
            if model == "openai" and settings.openai_api_key:
                return await self._generate_openai_embedding(text)
            else:
                return await self._generate_sentence_transformer_embedding(text)
        except Exception as e:
            raise Exception(f"Embedding generation failed: {str(e)}")
    
    async def _generate_openai_embedding(self, text: str) -> List[float]:
        """Generate embedding using OpenAI API"""
        try:
            response = self.openai_client.embeddings.create(
                model="text-embedding-ada-002",
                input=text
            )
            return response.data[0].embedding
        except Exception as e:
            raise Exception(f"OpenAI embedding failed: {str(e)}")
    
    async def _generate_sentence_transformer_embedding(self, text: str) -> List[float]:
        """Generate embedding using SentenceTransformer"""
        try:
            if not self.sentence_transformer:
                raise Exception("SentenceTransformer not available")
            embedding = self.sentence_transformer.encode(text)
            return embedding.tolist()
        except Exception as e:
            raise Exception(f"SentenceTransformer embedding failed: {str(e)}")
    
    async def generate_embeddings_batch(self, texts: List[str], model: str = "openai") -> List[List[float]]:
        """Generate embeddings for multiple texts"""
        embeddings = []
        for text in texts:
            embedding = await self.generate_embedding(text, model)
            embeddings.append(embedding)
        return embeddings
    
    def calculate_similarity(self, embedding1: List[float], embedding2: List[float]) -> float:
        """Calculate cosine similarity between two embeddings"""
        try:
            vec1 = np.array(embedding1)
            vec2 = np.array(embedding2)
            
            # Calculate cosine similarity
            dot_product = np.dot(vec1, vec2)
            norm1 = np.linalg.norm(vec1)
            norm2 = np.linalg.norm(vec2)
            
            if norm1 == 0 or norm2 == 0:
                return 0.0
            
            similarity = dot_product / (norm1 * norm2)
            return float(similarity)
            
        except Exception as e:
            print(f"Similarity calculation failed: {e}")
            return 0.0
    
    def find_most_similar(self, query_embedding: List[float], 
                         chunk_embeddings: List[Tuple[str, List[float]]], 
                         top_k: int = 5) -> List[Tuple[str, float]]:
        """Find most similar chunks to query"""
        similarities = []
        
        for chunk_id, chunk_embedding in chunk_embeddings:
            similarity = self.calculate_similarity(query_embedding, chunk_embedding)
            similarities.append((chunk_id, similarity))
        
        # Sort by similarity (descending)
        similarities.sort(key=lambda x: x[1], reverse=True)
        
        return similarities[:top_k]
    
    def count_tokens(self, text: str) -> int:
        """Count tokens in text using tiktoken"""
        try:
            return len(self.encoding.encode(text))
        except Exception as e:
            print(f"Token counting failed: {e}")
            return len(text.split())  # Fallback to word count
    
    def chunk_text_by_tokens(self, text: str, max_tokens: int = 1000, overlap: int = 200) -> List[str]:
        """Split text into chunks based on token count"""
        tokens = self.encoding.encode(text)
        chunks = []
        
        for i in range(0, len(tokens), max_tokens - overlap):
            chunk_tokens = tokens[i:i + max_tokens]
            chunk_text = self.encoding.decode(chunk_tokens)
            chunks.append(chunk_text)
        
        return chunks
